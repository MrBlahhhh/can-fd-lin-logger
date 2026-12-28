#pragma once

#include <array>
#include <cstdint>

// Board-level policy only. No peripheral, GPIO or transport dependencies.
namespace rev_i {

enum class Bus : std::uint8_t { can1, can2, can3, lin };
constexpr unsigned index(Bus bus) { return static_cast<unsigned>(bus); }
constexpr bool external(Bus bus) { return bus == Bus::can1 || bus == Bus::can3; }

namespace pin {
constexpr std::array<unsigned, 4> request{12, 13, 14, 2};
constexpr unsigned heart = 5, vehicle_monitor = 44, lin_wake = 4;
constexpr unsigned cs1_request = 8, cs3_request = 15;
constexpr unsigned sd_d0 = 9, sd_clk = 10, sd_cmd = 11, sd_cd_n = 43;
} // namespace pin

enum class Mode : std::uint8_t { passive, pressure_ack, transmit };
using Plan = std::array<Mode, 4>;

// The adapter checks these against actual controller state. ready[i] means
// configured for this plan and bitrate, stale work cleared, TX recessive.
// GPIO44 senses VEH_OK via R43. Include any latched drop in fault.
struct Checks {
    bool vehicle_ok = false;
    bool fault = true;
    std::array<bool, 4> ready{};
};

class Interlock {
public:
    // Bench-verify the 3 ms period against both RC timers and scheduler jitter.
    static constexpr unsigned half_period_us = 1500, edge_deadline_us = 3000;

    // write(gpio, high) must be synchronous. A single owner serializes all calls.
    template<class Write> void stop(Write&& write) {
        running_ = enabled_ = high_ = false;
        plan_ = {};
        // Withdraw all requests before a falling edge can clock the second timer.
        for (auto gpio : pin::request) write(gpio, false);
        write(pin::heart, false);
    }

    // Call only for an explicit new authorization, with all gates already closed.
    template<class Write> bool arm(Plan plan, const Checks& checks, std::uint64_t us, Write&& write) {
        const bool stopped = !running_;
        stop(write);
        if (!stopped || checks.fault || !checks.vehicle_ok) return false;
        bool any = false;
        for (unsigned i = 0; i < plan.size(); ++i) {
            const auto mode = plan[i];
            if (mode == Mode::passive) continue;
            if (!checks.ready[i]) return false;
            if (mode != Mode::transmit &&
                !(mode == Mode::pressure_ack && i == index(Bus::can2))) return false;
            any = true;
        }
        if (!any) return false;
        plan_ = plan;
        edge_us_ = us;
        running_ = high_ = true;
        write(pin::heart, true);
        return true;
    }

    // A late or faulted service call discards the plan. Recovery never rearms.
    template<class Write> bool service(std::uint64_t us, bool vehicle_ok, bool fault, Write&& write) {
        if (!running_) return false;
        if (!vehicle_ok || fault || us < edge_us_ || us - edge_us_ >= edge_deadline_us) {
            stop(write);
            return false;
        }
        if (us - edge_us_ >= half_period_us) {
            edge_us_ = us;
            high_ = !high_;
            write(pin::heart, high_);
            if (!enabled_ && !high_) {
                for (unsigned i = 0; i < plan_.size(); ++i)
                    if (plan_[i] != Mode::passive) write(pin::request[i], true);
                enabled_ = true;
            }
        }
        return true;
    }

    // Check immediately after a successful service() on the same owner.
    // Normal TWAI for pressure ACK is deliberately excluded.
    bool may_queue(Bus bus) const {
        return enabled_ && index(bus) < plan_.size() && plan_[index(bus)] == Mode::transmit;
    }

private:
    Plan plan_{};
    std::uint64_t edge_us_ = 0;
    bool running_ = false, enabled_ = false, high_ = false;
};

} // namespace rev_i
