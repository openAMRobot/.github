---
name: harness-firmware-review
description: Review checklist and host-test approach for the OpenAMRobot STM32H723 base controller and upper-body firmware (micro-ROS over UDP). Agents write, review and test ordinary firmware; safety-critical paths are tier C. Use when reviewing a firmware PR or auditing firmware repositories.
---

# Firmware review (ordinary firmware: tier B; safety-critical paths: tier C)

## Checklist
- Command timeout: no new command within the configured window drives outputs to the safe state; the window is a register value.
- Independent watchdog (IWDG) fed only from the main loop health, never from an interrupt or a timer that runs while the loop is stuck.
- micro-ROS agent loss and reconnect: outputs go safe on loss; reconnection does not replay old commands.
- STM32H7 data cache and DMA: Ethernet and other DMA buffers in a non-cacheable MPU region or with explicit clean and invalidate; a classic source of corrupted frames on H723.
- ISR work bounded; no blocking calls, no heap use, no printf in interrupts. Shared data between ISR and tasks is volatile and accessed atomically or under a critical section.
- Stack sizes measured (watermark) for every RTOS task; priorities documented.
- Integer overflow on encoder counters and time stamps (wrap-around handled); units explicit in names.
- Limits (current, speed, acceleration) come from one configuration header that mirrors the register, with a test that compares them.
- Gate A Teensy/MPU6500 and Gate B STM32/ICM-42688-P material stays distinct (register).

## Host tests
The portable C core (agreed direction) builds on the host with CMake and runs with Unity or GoogleTest: kinematics, protocol encoding and decoding, timeout state machine, limit clamping. Agents add these tests under `test/` and may change ordinary firmware with them. HIL and bench tests are V5 and need a person. Agents never flash, energize or move hardware.

## Output
Findings in `.harness-out/findings.csv` with file and line, risk, and a proposed test. A change on a safety path (maintainers.yaml safety_paths, pins) is drafted only as a [SAFETY-PROPOSAL] draft PR and is needs-human:safety for the electrical owner, who is code owner of the firmware repositories. Other findings are fixed in an ordinary PR.
