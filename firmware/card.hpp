#pragma once

#include "live.hpp"

namespace rev_i {

// Owned by the storage task. Also pass any latched power/card-loss event
// through fault, even if both levels have since recovered.
class CardPermit {
    bool active_ = false;
public:
    void stop() { active_ = false; }
    bool start(bool present, bool vehicle_ok, bool fault) {
        active_ = present && vehicle_ok && !fault;
        return active_;
    }
    bool may_write(bool present, bool vehicle_ok, bool fault) {
        if (!present || !vehicle_ok || fault) stop();
        return active_;
    }
};

// CRC-32/ISO-HDLC. Detect accidental corruption in a self-contained
// 512-byte sector. This cannot make a card or file system power-fail safe.
inline std::uint32_t card_crc32(const std::uint8_t* bytes, unsigned count) {
    std::uint32_t crc = 0xffffffffU;
    while (count--) {
        crc ^= *bytes++;
        for (unsigned i = 0; i < 8; ++i)
            crc = (crc >> 1) ^ ((crc & 1) ? 0xedb88320U : 0U);
    }
    return ~crc;
}

class CardSector {
public:
    using Block = std::array<std::uint8_t, 512>;

    CardSector(std::uint64_t session, std::uint32_t number) {
        store(4, session, 8);
        store(12, number, 4);
    }

    // On a full block, retain this packet for the next block.
    bool append(const Packet& p) {
        if (!valid_packet(p.bytes.data(), p.length) || used_ + 1 + p.length > end)
            return false;
        block_[used_++] = std::uint8_t(p.length);
        std::copy_n(p.bytes.begin(), p.length, block_.begin() + used_);
        used_ += p.length;
        return true;
    }

    std::optional<Block> seal() {
        if (used_ == start || !session_id(block_)) return {};
        store(end, card_crc32(block_.data(), end), 4);
        return block_;
    }

    // Keep the source block immutable until recovery returns. Check the
    // entire sector before delivering even the first packet.
    // Recovery ends at the first bad, missing, stale or reordered sector.
    template<class Visit> static bool recover(const Block& block, std::uint64_t session,
                                             std::uint32_t number, Visit&& visit) {
        if (!session || session_id(block) != session || le32(&block[12]) != number ||
            block[0] != 'B' || block[1] != 'L' || block[2] != 'I' || block[3] != 1 ||
            le32(&block[end]) != card_crc32(block.data(), end))
            return false;
        unsigned pos = start;
        while (pos < end && block[pos]) {
            const unsigned n = block[pos++];
            if (pos + n > end || !valid_packet(&block[pos], n)) return false;
            pos += n;
        }
        if (pos == start || !std::all_of(block.begin() + pos, block.begin() + end,
                                         [](std::uint8_t x) { return x == 0; }))
            return false;
        for (unsigned i = start; i < pos;) {
            Packet p{};
            p.length = block[i++];
            std::copy_n(block.begin() + i, p.length, p.bytes.begin());
            visit(p);
            i += p.length;
        }
        return true;
    }

private:
    static constexpr unsigned start = 16, end = 508;
    Block block_{'B', 'L', 'I', 1};
    unsigned used_ = start;

    void store(unsigned offset, std::uint64_t value, unsigned width) {
        for (unsigned i = 0; i < width; ++i) block_[offset + i] = std::uint8_t(value >> (8*i));
    }

    static std::uint64_t session_id(const Block& b) {
        return le32(&b[4]) | (std::uint64_t(le32(&b[8])) << 32);
    }

    static bool valid_packet(const std::uint8_t* b, unsigned length) {
        if (length < Packet::header || b[0] != 1) return false;
        Frame f{};
        f.bus = Bus(b[1]);
        f.flags = b[2];
        f.dlc = b[3];
        f.id = le32(b + 4);
        const auto n = f.size();
        return n && length == Packet::header + *n;
    }
};

} // namespace rev_i
