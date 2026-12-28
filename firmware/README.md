# Rev H live capture helpers

Portable C++17 code for the [Rev H wiring](../design.json). [Host tests](test.cpp) run with simulated GPIO, clocks and SPI. There is **no flashable image**. The ESP-IDF adapters, device initialization, interrupt handling, controller writes, TWAI and LIN capture, transport and host importer remain to be implemented. No hardware timing, bus load, fault response or vehicle operation has been verified.

Run from the repository root on a Linux host with assertions enabled.

```sh
mkdir -p .build
c++ -std=c++17 -Wall -Wextra -Werror -pedantic firmware/test.cpp -o .build/test-h
.build/test-h
```

## Startup and authorization

Use one owner for [Interlock](rev_h.hpp). Supply a synchronous, nonthrowing `write(unsigned gpio, bool high)`. Use ESP monotonic microseconds for all times. Bus numbers also index the plan and counters.

| Bus | Port | Controller | Request GPIO | Default |
| --- | --- | --- | --- | --- |
| 0 | J2 | U9, SPI A, CAN FD or Classic | 12 | Listen only |
| 1 | J3 | Internal TWAI, Classic only | 13 | Listen only |
| 2 | J4 | U11, SPI B, CAN FD or Classic | 14 | Listen only |
| 3 | J5 | LIN UART | 2 | TX inhibited |

1. Preload outputs low before enabling them. Call `stop(write)` for requests and GPIO8 heartbeat. Separately lower both CS requests on GPIO10/11 and LIN enable on GPIO4. Keep GPIO9 (VEH_MON via R43) an input. Set controller TX outputs recessive, flush stale work and start passive. Enable LIN reception only with valid vehicle power and UART idle high.
2. Leave the plan empty for silent capture on a vehicle. A dedicated **two-node pressure link** needs an acknowledger for the pressure node's normal TWAI mode. Verify its saved bitrate (default 500 kbit/s) and external termination at both ends. Only with explicit permission on that dedicated link, select `Mode::pressure_ack` for J3 and configure TWAI in normal mode. This allows ACK and error signaling. `may_queue()` still denies payloads. Keep that mode off vehicle taps. See [Espressif TWAI modes](https://docs.espressif.com/projects/esp-idf/en/release-v5.4/esp32s3/api-reference/peripherals/twai.html#operating-modes).
3. Set `Mode::transmit` only for explicitly authorized channels. With the gates closed, verify bitrate, mode, idle TX and cleared queues before marking each selected channel ready in `Checks`. Arm once per authorization with `arm(plan, checks, now_us, write)`. A successful arm starts the heartbeat. Requests stay low until its first falling edge.
4. Call `service(now_us, vehicle_ok, fault, write)` at least every 500 µs and immediately before checking `may_queue(bus)`. A successful service alone does not authorize payloads. The target period is 3 ms, toggling every 1.5 ms. A 3 ms gap since the last edge, time reversal, low vehicle monitor or fault discards the plan. Latch even brief monitor drops in the adapter. Include loss of authorization, controller errors, bus-off, failed SPI and task stalls in fault handling. Never run the heartbeat from autonomous PWM.
5. Stop before reconfiguration, reset or sleep and on any fault. `stop` drops requests before forcing GPIO8 low. Clear pending controller work, restore passive operation and require fresh authorization after recovery. Do not retain pin levels across reset or sleep.

U16 clears both halves of U18. A high heartbeat held through reset release can start the first timer. A falling edge while the first output is high starts the second. U17 gates each request with the second output. GPIO9 only reports the supervisor. There is no TX_PERMIT readback. Scope both edges, startup and loss of heartbeat, reset, brownout and key-off with USB present before enabling any driver. Check both 180 kΩ / 100 nF timers over tolerances and scheduling jitter. See [74HC123 timing and logic](https://assets.nexperia.com/documents/data-sheet/74HC_HCT123.pdf) and [TPS3808 reset behavior](https://www.ti.com/lit/ds/symlink/tps3808.pdf).

## MCP2518FD receive adapter

Create a separate [Mcp2518](mcp2518.hpp) instance and port per external controller. The port supplies `sck_hz()`, `sysclk_hz()`, `now_us()`, `write(gpio, high)` and `bool transfer(const uint8_t* tx, uint8_t* rx, unsigned bytes)`. Each transfer is synchronous, full duplex and nonthrowing. Disable native CS. A **high** request on GPIO10 for J2 or GPIO11 for J4 selects the device through [U19](https://assets.nexperia.com/documents/data-sheet/74LVC2G04.pdf). Respect CS setup, hold and inactive times including inverter delay. Verify actual clocks. Start at 16 MHz SCK with 40 MHz SYSCLK and cap all traffic including writes at 0.85 × SYSCLK / 2 (17 MHz here).

Configure FIFO 1 as RX with 64-byte payload slots, `RXTSEN=1` and `SID11EN=0`. At 40 MHz use `TBCPRE=39`, `TBCEN=1`, `TSEOF=0` and `TSRES=0` for 1 MHz start-of-frame timestamps. See the [controller data sheet](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/External-CAN-FD-Controller-with-SPI-Interface-DS20006027B.pdf), registers 3-11 and 3-12 and sections 3.3 and 4.3.

Call `sync()` independently on each instance, for example every 250 ms. It brackets a CiTBC read with ESP timestamps, rejects brackets over 100 µs and uses the midpoint as an anchor. Signed 32-bit modular differences handle wraps and frames queued just before the anchor. A gap over one second or a clock step over 500 µs invalidates the previous epoch. On reset, call `reset_clock()`, discard stale objects and sync again. Missing an entire counter wrap is ambiguous. Unmapped, stale or future frame times fall back to ESP receive time with `HostTime` set. Measure actual alignment on the bench.

| Result of `peek(frame)` | Adapter action |
| --- | --- |
| `empty` | Wait for more data. |
| `overflow` | Call `stream.overflow(bus)` once per latched event, clear the hardware indication and retry. |
| `fault` | Stop active drivers and recover the controller or transport. Discard the output argument. |
| `ready` | Call `stream.push(frame)` once, then advance FIFO 1 with UINC exactly once even if the software queue was full. Recover on an uncertain write. |

Reads use READ_CRC with up to three attempts on checksum mismatch. A transport failure ends the transaction. The reader avoids address rollover, waits for a nonempty FIFO and requires two consecutive equal FIFOCI samples within three reads because a wrong index can pass CRC. The target driver must also implement the remaining [Microchip silicon errata DS80000789F](https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/Errata/MCP2518FD-Silicon-Errata-and-Data-Sheet-Clarification-DS80000789.pdf). Enable SECIE and DEDIE, treat either indication as RAM corruption, handle FERRIF and use single-byte IOCON writes. When clearing OSCDIS allow at least 50 SYSCLK cycles after that byte and require two consecutive OSCRDY highs. Repeat the wake sequence on failure.

## Live records

Serialize access to [Stream<N>](live.hpp). The bounded queue drops the newest valid record when full. Validate input with `Frame::size()` first. Invalid frames return false without changing counters. Send only `front()->length` bytes from `front()->bytes` and call `pop()` once accepted. Supply message boundaries, reconnect handling and a boot/session identifier in the transport. Export the final per-bus `counters()` to expose losses after the last delivered record.

| Byte offset | Little-endian field |
| --- | --- |
| 0 | Version 1 |
| 1 | Bus number from the table above |
| 2 | Bits 0–5 in order are Extended, Remote, BRS, FD, ESI and HostTime |
| 3 | Raw CAN DLC or LIN response length, 0–9 including any checksum |
| 4–7 | Right-aligned CAN ID or raw LIN protected ID with parity |
| 8–15 | ESP monotonic microseconds. Set HostTime for TWAI, LIN and any receive-time fallback. |
| 16–19 | Per-bus sequence starting at 1, including valid records dropped locally |
| 20–23 | Per-bus cumulative queue drops |
| 24–27 | Per-bus cumulative hardware overflow observations. One event may cover multiple lost frames. |
| 28 onward | Payload. Remote frames have zero bytes. Classic data uses min(DLC, 8). FD DLC 9–15 maps to 12, 16, 20, 24, 32, 48 and 64 bytes. |

All three counters wrap at 32 bits. Keep bus, identifier and extended-ID flag together when indexing frames. Identical numeric IDs can carry unrelated data on different networks.
