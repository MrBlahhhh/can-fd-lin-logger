#pragma once

#include "rev_i.hpp"
#include <algorithm>
#include <cstddef>
#include <optional>

namespace rev_i {

// One independent 1 MHz CiTBC per MCP. Bracket every counter read with
// monotonic ESP timestamps. Refresh the offset to bound oscillator drift.
class Timebase {
public:
    void reset() { valid_ = false; }

    bool sync(std::uint64_t before_us, std::uint32_t counter, std::uint64_t after_us) {
        if (after_us < before_us || after_us - before_us > 100) return false;
        const auto mid = before_us + (after_us - before_us) / 2;
        if (valid_) {
            const auto elapsed = mid - host_;
            const auto ticks = std::uint32_t(counter - tick_);
            // A large step may be a chip reset. Discard the old epoch and
            // require an explicit fresh sample after draining stale data.
            if (mid < host_ || elapsed > 1000000 || ticks > elapsed + 500 || elapsed > ticks + 500ULL) {
                reset();
                return false;
            }
        }
        host_ = mid;
        tick_ = counter;
        valid_ = true;
        return true;
    }

    std::optional<std::uint64_t> map(std::uint32_t tick, std::uint64_t now_us) const {
        if (!valid_ || now_us < host_ || now_us - host_ > 1000000) return {};
        // Nearest signed modular difference, including frames already in
        // the receive FIFO when the anchor was sampled.
        const std::uint32_t delta = tick - tick_;
        const std::int64_t diff = delta <= 0x7fffffffU ? delta : std::int64_t(delta) - (1LL << 32);
        if (diff < 0 && std::uint64_t(-diff) > host_) return {};
        const auto stamp = diff < 0 ? host_ - std::uint64_t(-diff) : host_ + std::uint64_t(diff);
        if (stamp > now_us || now_us - stamp > 1000000) return {};
        return stamp;
    }

private:
    std::uint64_t host_ = 0;
    std::uint32_t tick_ = 0;
    bool valid_ = false;
};

// CAN flags use the MCP2518FD R1 bits 4..8 shifted down by four.
// HostTime distinguishes an ESP receive timestamp from a mapped SOF.
enum Flag : std::uint8_t { Extended = 1, Remote = 2, Brs = 4, Fd = 8, Esi = 16, HostTime = 32 };

struct Frame {
    Bus bus{};
    std::uint32_t id{};
    std::uint64_t us{};
    std::uint8_t flags{}, dlc{};
    std::array<std::uint8_t, 64> data{};

    std::optional<unsigned> size() const {
        if (index(bus) >= 4 || flags > 63) return {};
        if (bus == Bus::lin) {
            if (id > 255 || dlc > 9 || flags != HostTime) return {};
            return dlc; // raw protected ID, up to eight bytes and checksum
        }
        if (bus == Bus::can2 && !(flags & HostTime)) return {};
        if (id > ((flags & Extended) ? 0x1fffffffU : 0x7ffU) || dlc > 15) return {};
        if (flags & Fd) {
            if (!external(bus) || (flags & Remote)) return {};
            constexpr unsigned bytes[]{0,1,2,3,4,5,6,7,8,12,16,20,24,32,48,64};
            return bytes[dlc];
        }
        if (flags & (Brs | Esi)) return {};
        return flags & Remote ? 0U : std::min<unsigned>(dlc, 8);
    }
};

inline std::uint32_t le32(const std::uint8_t* p) {
    return std::uint32_t(p[0]) | (std::uint32_t(p[1]) << 8) |
           (std::uint32_t(p[2]) << 16) | (std::uint32_t(p[3]) << 24);
}

struct Packet {
    static constexpr unsigned header = 28;
    std::array<std::uint8_t, header + 64> bytes{};
    unsigned length{};
};

// Single owner, bounded, drop-newest. Count hardware overflow events
// separately because a latched overflow flag need not mean just one frame.
template<std::size_t Capacity> class Stream {
    static_assert(Capacity != 0);
public:
    struct Counters { std::uint32_t sequence{}, dropped{}, overflows{}; };
    void overflow(Bus bus) {
        if (index(bus) < counts_.size()) ++counts_[index(bus)].overflows;
    }
    const auto& counters() const { return counts_; }

    bool push(const Frame& frame) {
        const auto n = frame.size();
        if (!n) return false;
        auto& count = counts_[index(frame.bus)];
        ++count.sequence;
        if (used_ == Capacity) {
            ++count.dropped;
            return false;
        }
        auto& out = records_[(head_ + used_) % Capacity];
        out.length = Packet::header + *n;
        auto& b = out.bytes;
        b[0] = 1; // wire version
        b[1] = std::uint8_t(frame.bus);
        b[2] = frame.flags;
        b[3] = frame.dlc;
        auto put = [&](unsigned offset, std::uint64_t value, unsigned width) {
            for (unsigned i = 0; i < width; ++i) b[offset + i] = std::uint8_t(value >> (8*i));
        };
        put(4, frame.id, 4);
        put(8, frame.us, 8);
        put(16, count.sequence, 4);
        put(20, count.dropped, 4);
        put(24, count.overflows, 4);
        std::copy_n(frame.data.begin(), *n, b.begin() + Packet::header);
        ++used_;
        return true;
    }
    const Packet* front() const { return used_ ? &records_[head_] : nullptr; }
    void pop() {
        if (!used_) return;
        head_ = (head_ + 1) % Capacity;
        --used_;
    }
private:
    std::array<Packet, Capacity> records_{};
    std::array<Counters, 4> counts_{};
    std::size_t head_{}, used_{};
};

} // namespace rev_i
