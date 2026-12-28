#include "mcp2518.hpp"
#include "card.hpp"
#include <cassert>
#include <cstdio>

using namespace rev_i;

#ifdef NDEBUG
#error Run tests with assertions enabled.
#endif

static void interlock_test() {
    Interlock tx;
    std::array<bool, 49> pins{};
    pins.fill(true);
    bool stopping = true;
    auto drive = [&](unsigned gpio, bool high) {
        if (stopping && gpio == 5 && !high)
            assert(!pins[12] && !pins[13] && !pins[14] && !pins[2]);
        pins.at(gpio) = high;
    };
    const Plan one{Mode::transmit};
    const Checks valid{true, false, {true, true, true, true}};
    tx.stop(drive);
    stopping = false;
    assert(!pins[5] && !pins[12] && !pins[13] && !pins[14] && !pins[2]);
    assert(!tx.arm({}, valid, 0, drive));
    assert(!tx.arm({Mode::pressure_ack}, valid, 0, drive));
    assert(!tx.arm(one, Checks{}, 0, drive));
    assert(!tx.arm(one, {true, false, {}}, 0, drive));
    assert(tx.arm(one, valid, 0, drive));
    assert(pins[5] && !pins[12] && !tx.may_queue(Bus::can1));
    assert(tx.service(1499, true, false, drive) && !pins[12]);
    assert(tx.service(1500, true, false, drive) && !pins[5] && pins[12]);
    assert(!pins[13] && !pins[14] && !pins[2]);
    assert(tx.may_queue(Bus::can1) && !tx.may_queue(Bus::can2));
    for (unsigned i = 2; i <= 4; ++i) {
        assert(tx.service(1500*i, true, false, drive) && pins[12]);
        assert(pins[5] == (i % 2 == 0));
    }
    stopping = true;
    assert(!tx.service(8001, false, false, drive));
    stopping = false;
    assert(!tx.service(9000, true, false, drive) && !pins[12]);
    assert(!tx.may_queue(Bus::can1));
    const Plan aux{Mode::passive, Mode::pressure_ack, Mode::transmit, Mode::transmit};
    assert(tx.arm(aux, valid, 20000, drive));
    assert(tx.service(21500, true, false, drive));
    assert(!pins[12] && pins[13] && pins[14] && pins[2]);
    assert(!tx.may_queue(Bus::can2) && tx.may_queue(Bus::can3) && tx.may_queue(Bus::lin));
    assert(!tx.service(24500, true, false, drive) && !pins[13] && !pins[2]);
    assert(tx.arm(aux, valid, 40000, drive));
    assert(!tx.service(40001, true, true, drive));
    assert(tx.arm(aux, valid, 50000, drive));
    assert(!tx.arm(one, valid, 51000, drive));
    assert(!tx.service(55000, true, false, drive));
    assert(tx.arm(one, valid, 60000, drive));
    assert(!tx.service(59999, true, false, drive));
}

static void clock_test() {
    Timebase a, b;
    assert(!a.map(0, 0));
    assert(a.sync(990, 0xfffffff0, 1010));
    assert(b.sync(998, 0xffffff00, 1002));
    assert(a.map(0x20, 1100) == 1048);
    assert(b.map(0xffffff30, 1100) == 1048);
    assert(a.sync(1099, 84, 1101));
    assert(a.map(0xfffffff0, 1100) == 1000);
    assert(!a.map(85, 1100)); // no future frames
    assert(!a.map(90, 1001101)); // stale anchor
    assert(!a.sync(2000, 984, 2200)); // slow read
    assert(!b.sync(100000, 0, 100001)); // unexpected reset
    assert(!b.map(0, 100001));
    b.reset();
    assert(b.sync(400, 500, 400));
    assert(!b.map(0, 400)); // before host boot
}

static void stream_test() {
    Stream<2> stream;
    Frame first{};
    first.id = 0x520;
    first.us = 0x0102030405060708;
    first.dlc = 15;
    first.flags = Fd | Brs;
    first.data[63] = 0xac;
    Frame second = first;
    second.bus = Bus::can2;
    assert(!stream.push(second)); // FD on J3
    second.flags = HostTime;
    second.dlc = 8;
    assert(stream.push(first) && stream.push(second));
    assert(!stream.push(first));
    stream.overflow(Bus::can1);
    const auto* p = stream.front();
    assert(p && p->length == 92 && p->bytes[91] == 0xac);
    assert(p->bytes[0] == 1 && p->bytes[1] == 0 && p->bytes[3] == 15);
    assert(le32(&p->bytes[4]) == 0x520 && le32(&p->bytes[8]) == 0x05060708);
    assert(le32(&p->bytes[12]) == 0x01020304 && le32(&p->bytes[16]) == 1);
    stream.pop();
    p = stream.front();
    assert(p && p->length == 36 && p->bytes[1] == 1 && le32(&p->bytes[4]) == 0x520);
    assert(stream.push(first));
    stream.pop();
    p = stream.front();
    assert(le32(&p->bytes[16]) == 3 && le32(&p->bytes[20]) == 1 && le32(&p->bytes[24]) == 1);
    stream.pop();
    assert(!stream.front());
    second.flags = Remote;
    assert(!second.size());
    second.flags |= HostTime;
    assert(second.size() == 0);
    second.bus = Bus::lin;
    second.flags = HostTime;
    second.id = 0xc1;
    second.dlc = 9;
    assert(second.size() == 9 && stream.push(second));
    second.dlc = 10;
    assert(!stream.push(second));
    first.id = 0x800;
    assert(!stream.push(first));
    first.id = 0;
    first.flags |= Remote;
    assert(!stream.push(first));
}

static void card_test() {
    static_assert(pin::sd_d0 == 9 && pin::sd_clk == 10 && pin::sd_cmd == 11 && pin::sd_cd_n == 43);
    static_assert(pin::vehicle_monitor == 44 && pin::lin_wake == 4);
    CardPermit permit;
    assert(!permit.may_write(true, true, false));
    assert(!permit.start(false, true, false));
    assert(!permit.start(true, false, false));
    assert(!permit.start(true, true, true));
    assert(permit.start(true, true, false) && permit.may_write(true, true, false));
    assert(!permit.may_write(true, false, false) && !permit.may_write(true, true, false));
    assert(permit.start(true, true, false) && !permit.may_write(false, true, false));
    assert(!permit.may_write(true, true, false));
    assert(permit.start(true, true, false) && !permit.may_write(true, true, true));
    assert(!permit.may_write(true, true, false));
    const std::uint8_t check[] = "123456789";
    assert(card_crc32(check, 9) == 0xcbf43926U);

    constexpr std::uint64_t session = 0x0102030405060708ULL;
    constexpr unsigned number = 17;
    Stream<2> stream;
    Frame frame{};
    frame.flags = Fd;
    frame.dlc = 15;
    frame.data[63] = 37;
    assert(stream.push(frame));
    const Packet full = *stream.front();
    stream.pop();
    frame.dlc = 0;
    assert(stream.push(frame));
    CardSector sector(session, number);
    assert(!sector.seal());
    assert(!sector.append(Packet{}));
    auto malformed = full;
    malformed.length = 93;
    assert(!sector.append(malformed));
    CardSector zero(0, number);
    assert(zero.append(full) && !zero.seal());
    assert(sector.append(*stream.front()));
    for (unsigned i = 0; i < 4; ++i) assert(sector.append(full));
    assert(!sector.append(full)); // 29 + 5*93 would cross the CRC field
    const auto out = sector.seal();
    assert(out && (*out)[4] == 8 && (*out)[11] == 1 && (*out)[12] == 17);
    unsigned seen = 0;
    auto visit = [&](const Packet& p) {
        const auto& expect = seen++ ? full : *stream.front();
        assert(p.length == expect.length &&
               std::equal(p.bytes.begin(), p.bytes.begin() + p.length, expect.bytes.begin()));
    };
    assert(CardSector::recover(*out, session, number, visit) && seen == 5);
    assert(!CardSector::recover(*out, session + 1, number, visit));
    assert(!CardSector::recover(*out, session, number + 1, visit));
    auto broken = *out;
    broken[105] ^= 73;
    assert(!CardSector::recover(broken, session, number, visit));
    for (unsigned n = 0; n < out->size(); ++n) {
        broken = *out;
        for (unsigned i = n; i < out->size(); ++i) broken[i] ^= 0xff;
        assert(!CardSector::recover(broken, session, number, visit));
    }
    for (unsigned i : {0U, 45U, 46U, 47U, 507U}) {
        broken = *out;
        broken[i] = 255; // malformed header, length, version, channel or padding
        const auto crc = card_crc32(broken.data(), 508);
        for (unsigned j = 0; j < 4; ++j) broken[508+j] = std::uint8_t(crc >> (8*j));
        assert(!CardSector::recover(broken, session, number, visit));
    }
    assert(seen == 5); // no partial delivery

    // Exactly 492 bytes of records, with no padding to terminate the loop.
    CardSector packed(session, number);
    stream.pop();
    for (auto dlc : {0, 1, 13, 15, 15, 15, 15}) {
        frame.dlc = std::uint8_t(dlc);
        assert(stream.push(frame) && packed.append(*stream.front()));
        stream.pop();
    }
    const auto exact = packed.seal();
    assert(exact && (*exact)[507] == 37 && !packed.append(full));
    unsigned count = 0;
    assert(CardSector::recover(*exact, session, number, [&](const Packet&) { ++count; }));
    assert(count == 7);
}

struct Port {
    unsigned sck = 16000000, sysclk = 40000000, selects = 0, expected_cs = 8;
    unsigned bad_crc = 0, statuses = 0, messages = 0, offset = 76;
    std::array<unsigned, 3> indices{4, 5, 5};
    bool selected = false, fail = false;
    enum class Phase { idle, setup, transfer, hold, deselect, release };
    Phase phase = Phase::idle;
    std::uint8_t status = 1;
    std::uint64_t now = 1000;
    unsigned sck_hz() const { return sck; }
    unsigned sysclk_hz() const { return sysclk; }
    std::uint64_t now_us() const { return now; }
    void write(unsigned pin, bool value) {
        assert(pin == expected_cs && value != selected);
        assert(phase == (value ? Phase::idle : Phase::deselect));
        selected = value;
        phase = value ? Phase::setup : Phase::release;
        if (value) ++selects;
    }
    void delay_ns(unsigned ns) {
        // Check real setup/hold limits including a nominal 10 ns path allowance.
        assert(ns >= 10);
        const auto scaled = std::uint64_t(ns - 10) * sck;
        if (phase == Phase::setup) {
            assert(selected && scaled >= 500000000);
            phase = Phase::transfer;
        } else if (phase == Phase::hold) {
            assert(selected && scaled >= 1000000000);
            phase = Phase::deselect;
        } else {
            assert(!selected && phase == Phase::release && scaled >= 2000000000);
            phase = Phase::idle;
        }
    }
    bool transfer(const std::uint8_t* tx, std::uint8_t* rx, unsigned n) {
        assert(selected && phase == Phase::transfer && (tx[0] & 0xf0) == 0xb0);
        phase = Phase::hold;
        if (fail) return false;
        const unsigned addr = (tx[0] & 15) * 256 + tx[1];
        std::fill_n(rx, n, 0);
        std::copy_n(tx, 3, rx);
        if (addr == 0x10) {
            assert(tx[2] == 4 && n == 9);
            rx[4] = 1; // CiTBC = 256
        } else if (addr == 0x60) {
            assert(tx[2] == 8 && n == 13);
            rx[3] = status;
            rx[4] = std::uint8_t(indices[statuses++ % 3]);
            rx[7] = std::uint8_t(offset);
            rx[8] = std::uint8_t(offset >> 8);
        } else {
            assert(addr == 0x44c && tx[2] == 19 && n == 81);
            ++messages;
            rx[3] = 3; rx[4] = 8; // SID 3, EID 1
            rx[7] = 0xd9; // IDE + FDF + BRS, DLC 9
            rx[11] = 19; rx[12] = 1;
            rx[15] = 0x55; rx[26] = 0xaa;
        }
        const auto crc = crc16(rx, n - 2);
        if (addr == 0x10) assert(crc == 0x62e5); // fixed independent vector
        rx[n - 2] = std::uint8_t(crc >> 8);
        rx[n - 1] = std::uint8_t(crc);
        if (bad_crc) { --bad_crc; rx[3] ^= 1; }
        std::fill_n(rx, 3, 0); // header sent on MOSI only
        return true;
    }
};

static void spi_test() {
    Port p;
    Mcp2518<Bus::can1, Port> a(p);
    assert(a.safe_clock(16000000, 40000000));
    assert(!a.safe_clock(16000001, 40000000));
    assert(!a.safe_clock(17000000, 40000000));
    assert(a.safe_clock(8500000, 20000000));
    assert(!a.safe_clock(8500001, 20000000));
    assert(!a.safe_clock(16000000, 40000001));
    assert(!a.safe_clock(16000000, 0));
    assert(!a.safe_clock(16000000, 20000000));
    assert(!a.safe_clock(0, 40000000));
    p.sck = 17000000;
    assert(!a.sync() && p.selects == 0);
    p.sck = 16000000;
    p.bad_crc = 1;
    assert(a.sync() && p.selects == 2 && !p.selected);
    p.now = 1100;
    Frame f;
    assert(a.peek(f) == Rx::ready && p.statuses == 3 && p.messages == 1);
    assert(f.id == (3U << 18) + 1 && f.bus == Bus::can1 && f.us == 1019);
    assert(f.size() == 12 && f.data[0] == 0x55 && f.data[11] == 0xaa);
    assert(f.flags == (Extended | Brs | Fd));
    p.status = 0;
    assert(a.peek(f) == Rx::empty);
    p.status = 9;
    assert(a.peek(f) == Rx::overflow);
    p.status = 1;
    p.indices = {1,2,3};
    assert(a.peek(f) == Rx::fault);
    p.indices = {1,1,1};
    p.offset = 77;
    assert(a.peek(f) == Rx::fault);
    p.offset = 2000;
    assert(a.peek(f) == Rx::fault);
    p.offset = 76;
    assert(p.messages == 1);
    p.bad_crc = 3;
    assert(a.peek(f) == Rx::fault && !p.selected && f.us == 1019);
    p.fail = true;
    assert(!a.sync() && !p.selected);
    assert(p.phase == Port::Phase::idle);
    p.fail = false;
    p.sck = 8500000;
    p.sysclk = 20000000;
    p.expected_cs = 15;
    Mcp2518<Bus::can3, Port> b(p);
    assert(b.peek(f) == Rx::ready && f.bus == Bus::can3 && f.us == 1100 && (f.flags & HostTime));
    assert(p.phase == Port::Phase::idle);
}

int main() {
    interlock_test();
    clock_test();
    stream_test();
    spi_test();
    card_test();
    std::puts("Rev I host tests passed: gating, timebase wrap, stream loss accounting, MCP2518FD READ_CRC, microSD recovery");
}
