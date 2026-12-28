#pragma once

#include "live.hpp"

namespace rev_i {

// DS20006027B §4.3. Shift C/A/N and payload MSB first, seed 0xffff.
// No reflected bits or final XOR. This is the controller's SPI checksum.
inline std::uint16_t crc16(const std::uint8_t* bytes, unsigned count) {
    std::uint16_t crc = 0xffff;
    while (count--) {
        crc ^= std::uint16_t(*bytes++) << 8;
        for (int i = 0; i < 8; ++i)
            crc = std::uint16_t((crc << 1) ^ ((crc & 0x8000) ? 0x8005 : 0));
    }
    return crc;
}

enum class Rx { empty, overflow, fault, ready };

// Reader for one preconfigured controller. Owns its clock offset.
// The port adapter owns the physical SPI peripheral, time and GPIO.
template<Bus Channel, class Port> class Mcp2518 {
    static_assert(external(Channel), "Only J2 and J4 use MCP2518FD");
    static constexpr unsigned cs = Channel == Bus::can1 ? pin::cs1_request : pin::cs3_request;
    static constexpr unsigned object_bytes = 76; // ID, control, timestamp, 64 bytes
    Port& port_;
    Timebase clock_{};

    bool read(unsigned address, std::uint8_t* dest, unsigned bytes) {
        // Only the controller SFRs and message RAM are used. Never rely on
        // address rollover. RAM transfer counts are words, SFR counts bytes.
        const bool ram = address >= 0x400;
        if (bytes == 0 || bytes > object_bytes || address >= 0xc00 ||
            address + bytes > (ram ? 0xc00U : 0x400U) || (ram && (address % 4 || bytes % 4)))
            return false;
        std::uint8_t tx[object_bytes + 5]{}, rx[object_bytes + 5]{};
        tx[0] = std::uint8_t(0xb0 | (address >> 8));
        tx[1] = std::uint8_t(address);
        tx[2] = std::uint8_t(ram ? bytes / 4 : bytes);
        for (unsigned retry = 0; retry < 3; ++retry) {
            const unsigned sck = port_.sck_hz();
            if (!safe_clock(sck, port_.sysclk_hz())) return false;
            // DS20006027B table 7-6, measured at the controller. Include
            // 10 ns for U19 (6.7 ns max at 3.0–3.6 V) and trace skew.
            const unsigned period_ns = (1000000000U + sck - 1) / sck;
            port_.write(cs, true); // active-high request, no native CS
            port_.delay_ns((period_ns + 1) / 2 + 10);
            const bool ok = port_.transfer(tx, rx, bytes + 5);
            port_.delay_ns(period_ns + 10);
            port_.write(cs, false);
            port_.delay_ns(2 * period_ns + 10); // SDO high-Z even on failure
            if (!ok) return false; // incomplete transaction needs transport recovery
            std::copy_n(tx, 3, rx);
            const auto check = (rx[bytes + 3] << 8) | rx[bytes + 4];
            if (crc16(rx, bytes + 3) == check) {
                std::copy_n(rx + 3, bytes, dest);
                return true;
            }
        }
        return false;
    }

public:
    explicit Mcp2518(Port& port) : port_(port) {}

    static constexpr bool safe_clock(unsigned sck, unsigned sysclk) {
        // 17 MHz rounds below the 59 ns minimum period. Keep margin
        // and enforce DS80000789F #4 even at a reduced system clock.
        return sck && sck <= 16000000 && sysclk && sysclk <= 40000000 &&
               200ULL * sck <= 85ULL * sysclk;
    }

    void reset_clock() { clock_.reset(); }

    bool sync() {
        std::uint8_t t[4];
        const auto before = port_.now_us();
        if (!read(0x010, t, sizeof t)) return false;
        return clock_.sync(before, le32(t), port_.now_us());
    }

    // FIFO 1 only. RXTSEN on, PLSIZE 64 B, SID11EN clear, user address
    // relative to RAM. Caller acknowledges consumption with UINC separately.
    Rx peek(Frame& out) {
        std::uint8_t state[8]; // C1FIFOSTA1 and C1FIFOUA1
        unsigned previous = 32;
        for (unsigned sample = 0; sample < 3; ++sample) {
            if (!read(0x060, state, sizeof state)) return Rx::fault;
            if (state[0] & 8) return Rx::overflow;
            if (!(state[0] & 1)) return Rx::empty;
            const unsigned current = state[1] & 31;
            // Erratum #6: a bad FIFOCI can have a valid CRC.
            if (current != previous) {
                previous = current;
                continue;
            }
            const auto offset = le32(state + 4);
            std::uint8_t obj[object_bytes];
            if (offset > 2048 - object_bytes || !read(0x400 + offset, obj, sizeof obj))
                return Rx::fault;
            const auto sid = le32(obj) & 0x7ffU;
            const auto eid = (le32(obj) >> 11) & 0x3ffffU;
            const auto ctrl = le32(obj + 4);
            Frame frame{};
            frame.bus = Channel;
            frame.flags = std::uint8_t((ctrl >> 4) & 31);
            frame.dlc = std::uint8_t(ctrl & 15);
            frame.id = frame.flags & Extended ? (sid << 18) | eid : sid;
            const auto length = frame.size();
            if (!length) return Rx::fault;
            const auto now = port_.now_us();
            const auto mapped = clock_.map(le32(obj + 8), now);
            frame.us = mapped.value_or(now);
            if (!mapped) frame.flags |= HostTime;
            std::copy_n(obj + 12, *length, frame.data.begin());
            out = frame;
            return Rx::ready;
        }
        return Rx::fault;
    }
};

} // namespace rev_i
