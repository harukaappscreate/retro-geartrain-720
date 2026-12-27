#!/usr/bin/env python3
"""Compares the pins in src/board.rs, src/rtc.rs and src/main.rs with the netlist that KiCad made from the schematic.
Copyright (c) 2026 haruka_apps. MIT License."""
import os, re
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
text = open(f'{root}/../hardware/retro-geartrain-720.net', encoding='utf-8').read(); net = {}
s3 = re.search(r'\(comp \(ref "(U\d+)"\)\s*\(value "ESP32-S3', text)[1]
for n in re.split(r'\(net \(code', text)[1:]:
    name = re.search(r'\(name "([^"]*)"', n)[1].split('/')[-1]
    for m in re.finditer(rf'\(node \(ref "{s3}"\) \(pin "\d+"\) \(pinfunction "([^"]*)"', n):
        for g in re.findall(r'IO(\d+)', m[1]): net[g] = name
read = lambda f: open(f'{root}/src/{f}', encoding='utf-8').read()
src = {}; order = {}
for f in ('board.rs', 'rtc.rs'):
    for s in re.finditer(r'pub fn new\(\n(.*?)\n    \) -> Self', read(f), re.S):
        got = re.findall(r"GPIO(\d+)<'static>,\s*// (\w+)", s[1]); src |= dict(got); order[len(order)] = [g for g, _ in got]
bad = [(g, n, net.get(g)) for g, n in src.items() if net.get(g) != n]
main = [re.findall(r'p\.GPIO(\d+)', m[0]) for m in re.finditer(r'(?:Motor|Eyes|Contacts|Rtc)::new\([^\n]*', read('main.rs'))]      # there they are named once more
wrong = [o for o in order.values() if o not in main]
missing = {g: n for g, n in net.items() if g not in src and not n.startswith('unconnected') and n not in ('BOOT', 'USB_DP', 'USB_DM', 'UART_TX', 'UART_RX')}
print(len(src), 'pins compared, wrong:', bad + wrong, 'not used:', missing); assert len(src) == 16 and not bad and not wrong and not missing
