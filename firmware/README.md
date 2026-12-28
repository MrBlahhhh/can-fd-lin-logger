# Rev I capture and microSD helpers

Portable C++17 code for the [Rev I wiring](../design.json). [Host tests](test.cpp) run with simulated GPIO, clocks and SPI. There is **no flashable image**. The ESP-IDF adapters, device initialization, interrupt handling, controller writes, TWAI and LIN capture, SDMMC and file I/O, live transport and host importer remain to be implemented. No hardware timing, bus load, fault response or vehicle operation has been verified.

Run from the repository root on a Linux host with assertions enabled.

```sh
mkdir -p .build
c++ -std=c++17 -Wall -Wextra -Werror -pedantic firmware/test.cpp -o .build/test-i
.build/test-i
```

## Startup and authorization

Use one owner for [Interlock](rev_i.hpp). Supply a synchronous, nonthrowing `write(unsigned gpio, bool high)`. Use ESP monotonic microseconds for all times. Bus numbers also index the plan and counters.

| Bus | Port | Controller | Request GPIO | Default |
| --- | --- | --- | --- | --- |
| 0 | J2 | U9, SPI A, CAN FD or Classic | 12 | Listen only |
| 1 | J3 | Internal TWAI, Classic only | 13 | Listen only |
| 2 | J4 | U11, SPI B, CAN FD or Classic | 14 | Listen only |
| 3 | J5 | LIN UART | 2 | TX inhibited |

1. Preload outputs low before enabling them. Call `stop(write)` for requests and the GPIO5 heartbeat. Separately lower both CS requests on GPIO8/15 and LIN wake on GPIO4. Disable the UART0 console and configure GPIO43/44 as inputs with no internal pulls. Use native USB for programming. Set controller TX outputs recessive, flush stale work and start passive.
2. Leave the plan empty for silent capture on a vehicle. A dedicated **two-node pressure link** needs an acknowledger for the pressure node's normal TWAI mode. Verify its saved bitrate (default 500 kbit/s) and external termination at both ends. Only with explicit permission on that dedicated link, select `Mode::pressure_ack` for J3 and configure TWAI in normal mode. This allows ACK and error signaling. `may_queue()` still denies payloads. Keep that mode off vehicle taps. See [Espressif TWAI modes](https://docs.espressif.com/projects/esp-idf/en/release-v5.4/esp32s3/api-reference/peripherals/twai.html#operating-modes).
3. Set `Mode::transmit` only for explicitly authorized channels. With the gates closed, verify bitrate, mode, idle TX and cleared queues before marking each selected channel ready in `Checks`. Arm once per authorization with `arm(plan, checks, now_us, write)`. A successful arm starts the heartbeat. Requests stay low until its first falling edge.
4. Call `service(now_us, vehicle_ok, fault, write)` at least every 500 µs and immediately before checking `may_queue(bus)`. A successful service alone does not authorize payloads. The target period is 3 ms, toggling every 1.5 ms. A 3 ms gap since the last edge, time reversal, low vehicle monitor or fault discards the plan. Latch even brief monitor drops in the adapter. Include loss of authorization, controller errors, bus-off, failed SPI and task stalls in fault handling. Never run the heartbeat from autonomous PWM.
5. Stop before reconfiguration, reset or sleep and on any fault. `stop` drops requests before forcing GPIO5 low. Separately lower GPIO4 to put LIN back to sleep. Clear pending controller work, restore passive operation and require fresh authorization after recovery. Do not retain pin levels across reset or sleep.

GPIO44 reads VEH_OK through R43. Both open-drain supervisors must release before it rises. [U16](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7) checks EN and the vehicle supply with a 12–28 ms release delay. [U21](https://www.ti.com/lit/ds/symlink/tlv803e.pdf#page=9) checks the 3.3 V supply with a 130–270 ms release delay. The timers can overlap. Wait for the actual input to go high. Any low clears both halves of U18. A high heartbeat held through reset release can start the first timer. A falling edge while the first output is high starts the second. U17 gates each request with the second output. There is no TX_PERMIT readback. Scope both edges, startup and loss of heartbeat, reset, brownout and key-off with USB present before enabling any driver. Check both 180 kΩ / 100 nF timers over tolerances and scheduling jitter. See [74HC123 timing and logic](https://assets.nexperia.com/documents/data-sheet/74HC_HCT123.pdf) and [TPS3808 reset behavior](https://www.ti.com/lit/ds/symlink/tps3808.pdf).

For LIN receive, first confirm VEH_OK and idle-high UART TX. Assert GPIO4, then wait at least 30 ms with stable power before using RX or declaring LIN ready. [U20](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7) holds EN down for up to 28 ms after its wake and sense inputs qualify. [U8](https://www.ti.com/lit/ds/symlink/tlin1029a-q1.pdf#page=10) also needs time to enter normal mode. GPIO2 stays low for passive capture. Bench-check EN, TXD and the bus across slow ramps, fast faults and key-off. The diode and C30 briefly bias TXD. They provide no storage power.

**A running processor does not imply a qualified rail.** The [supply screen](../review/THERMAL.md) puts a −4% full-load U2 output at 3.168 V. U21 can require 3.189 V to release VEH_OK and U20 can require 3.179 V to release LIN_EN. Separately, below 400 mA the light-load ripple allowance is 180 mV peak-to-peak. Neither supervisor is guaranteed to release in every case. Keep requests and the heartbeat low on a failed qualification, report the inhibit, and never bypass it by driving GPIO44. A high VEH_OK cannot confirm LIN_EN. Verify actual LIN reception before authorizing that port. See the [startup tests](../review/STARTUP.md).

## MCP2518FD receive adapter

Create one [Mcp2518](mcp2518.hpp) and SPI port per external controller. Y1 and Y3 independently drive OSC1 with nominal 40 MHz CMOS. Leave OSC2 open. Allow the [oscillator](https://datasheet.lcsc.com/datasheet/pdf/41fbc54e19cdf342bd08307e0e826d54.pdf?productCode=C2831465) to start after the rail settles, verify oscillator readiness and run with PLL and SYSCLK divider disabled. Measure frequency, duty (45–55%) and edges at OSC1 across load, temperature and supply corners. Table 7-3 lists 40 MHz as the maximum external input. Confirm positive oscillator tolerance with the vendor before relying on operation at this boundary.

The adapter supplies `sck_hz()`, `sysclk_hz()`, `now_us()`, `write(gpio, high)`, `delay_ns(unsigned ns)` and `bool transfer(const uint8_t* tx, uint8_t* rx, unsigned bytes)`. Use actual configured clocks with a stable divider through each transaction. Disable native CS. A **high** request on GPIO8 for J2 or GPIO15 for J4 selects the device through [U19](https://assets.nexperia.com/documents/data-sheet/74LVC2G14.pdf#page=7). GPIO18 is SPI B MOSI and GPIO16 is SCK. The [ESP32-S3 startup glitches](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf#page=19) include a high pulse on GPIO18. Ensure both CS pins stay high at the controllers until intentional selection. Use SPI mode 0 and synchronous, nonthrowing, full-duplex transfers. Finish or quiesce SCK before returning, including on failure.

Cap **all transactions including writes** at the lower of 16 MHz and 0.85 × SYSCLK / 2. Exactly 17 MHz gives only 58.82 ns per cycle, below the [59 ns minimum in Table 7-6](https://ww1.microchip.com/downloads/aemDocuments/documents/OTH/ProductDocuments/DataSheets/External-CAN-FD-Controller-with-SPI-Interface-DS20006027B.pdf#page=81). The helper waits at least half a cycle after selection, one cycle after the transfer and two cycles after deselection for SDO release. It adds 10 ns to each wait for U19 and trace skew, including on retries. Round delays **up** to the next available tick. At 16 MHz the requested waits are 42, 73 and 136 ns. Use the same guards in the write path. Verify actual edge timing and the MISO sampling window at both devices before increasing speed. Include R23 and GPIO routing delay in the J4 check.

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

## Optional microSD logging

Use one-bit SDMMC on J7 with D0 on GPIO9, CLK on GPIO10 and CMD on GPIO11. The remaining data pins have external pull-ups. After boot, read GPIO43 as active-low card detect through R44 and debounce before mounting. ROM TXD0 can drive this pin at reset. R44 limits current while the switch is closed. D4 shows the physical switch state after boot. It cannot confirm mount or write success.

Keep a separate bounded storage queue with its own drop counters. Never block bus service or the heartbeat on storage. With stable vehicle power, a debounced card and no fault, explicitly start [CardPermit](card.hpp). Recheck `may_write` immediately before every submission. Latch even brief monitor or removal events and pass them as faults. On key-off, any fault or card removal, **stop submitting writes** and discard unfinished work. Do not rely on a final flush. A powered USB connection can keep the CPU alive after key-off. Require a fresh mount, session and explicit start after recovery. Avoid logging on USB power alone.

Preallocate space while power is stable. Assign each recording a unique nonzero 64-bit session ID and number sectors from zero. Store the session ID with the recording metadata. Start a new session before a 32-bit sector index would wrap. Feed validated live packets to `CardSector::append`. If a valid packet will not fit, seal the block, submit it once, and retry the retained packet on the next block. Seal partial blocks periodically during stable operation. Record write faults and stop on an uncertain completion.

| Byte offset | Sector contents |
| --- | --- |
| 0–3 | ASCII `BLI` followed by version byte 1 |
| 4–11 | Little-endian session ID |
| 12–15 | Little-endian sector index |
| 16–507 | One or more packets, each preceded by its one-byte length, followed by zero padding |
| 508–511 | Little-endian CRC-32/ISO-HDLC over bytes 0–507 |

For recovery, scan consecutive blocks with `CardSector::recover` using the expected session ID and index. It verifies the CRC, framing and every record before delivery. Stop at the first failure. Power loss can still destroy the in-flight sector, earlier data, or filesystem metadata. Test real cards under load and repeated abrupt disconnects. The host tests simulate corrupt sectors and cuts at every byte boundary. They do not measure card behavior or provide a durability guarantee.
