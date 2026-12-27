#!/usr/bin/env python3
"""Runs the firmware in Espressif's QEMU, twice.
1. The image with the imitated board: a new clock looks for twelve, its zero is set, the time is set, somebody holds the cage, pushes a hand, pulls the plug.
   Every line has to be the same as on this computer.
2. The real program, but without the sensors. QEMU has neither them nor the clock chip, so only this much can be seen: it starts, sets up the motor driver,
   says that the chip is missing, looks for twelve o'clock, takes a time that is typed, and the time goes on.
  BARE=/tmp/bare.bin BLIND=/tmp/blind.bin ./build.sh ; tools/run_qemu.py qemu-system-xtensa /tmp/bare.bin /tmp/blind.bin
Copyright (c) 2026 haruka_apps. MIT License."""
import os, re, subprocess, sys, tempfile, threading, time
Q, bare, real = sys.argv[1:4]; here = os.path.dirname(os.path.abspath(__file__))
class Chip:
    def __init__(s, image):
        s.f = tempfile.NamedTemporaryFile(suffix='.bin', delete=False); s.f.write(open(image, 'rb').read().ljust(16 << 20, b'\xff')); s.f.close(); s.buf = b''
        s.p = subprocess.Popen([Q, '-nographic', '-M', 'esp32s3', '-m', '8M', '-drive', f'file={s.f.name},if=mtd,format=raw', '-monitor', 'none', '-serial', 'stdio'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        threading.Thread(target=s.read, daemon=True).start()
    def read(s):
        while b := s.p.stdout.read1(4096): s.buf += b
    def until(s, pattern, t):
        e = time.time() + t
        while time.time() < e:
            if m := re.search(pattern, s.buf): return m[0].decode('latin1').replace('\r', '')
            time.sleep(.1)
        print(s.buf.decode('latin1')[-1500:]); s.p.kill(); sys.exit(f'nothing like {pattern}')
    def type(s, text): s.p.stdin.write(text); s.p.stdin.flush()
    def end(s): s.p.kill(); os.unlink(s.f.name)
c = Chip(bare); got = c.until(rb'(?s) +0\.000 s .*END[^\r]*\r', 240); print(c.until(rb'\d+ ms of the clock in[^\r]*\r', 20).strip()); c.end()
want = subprocess.run(['cargo', 'run', '--release', '-q', '-p', 'geartrain-bench', '--example', 'tour'], cwd=here + '/../../software', capture_output=True, text=True).stdout
print(got); same = got.strip('\n') == want.strip('\n'); print(len(want.splitlines()), 'lines, the same as on this computer:', same); assert same
c = Chip(real); print(c.until(rb'RETRO GEARTRAIN 720 \S+\r', 60)); print(c.until(rb'CLOCK CHIP NOT FOUND[^\r]*\r', 30)); print(c.until(rb"looks for twelve[^\r]*\r", 30)); c.type(b'10:08\n'); print(c.until(rb'10:08:0\d looks[^\r]*\r', 30)); time.sleep(5); c.type(b'?'); print(c.until(rb'10:08:\d\d looks[^\r]*\r(?s:.*)10:08:\d\d looks[^\r]*\r', 30)); assert b'PANIC' not in c.buf; c.end()
