#!/bin/bash
# Makes everything in ../ again (KiCad 7). The shapes (../shape/export_spec.py) and the router (run_route.sh) are separate steps, see README.md
set -e; cd "$(dirname "$0")"
python3 make_3d.py; python3 make_lib.py; bash run_sch.sh; python3 place.py
python3 make_pcb.py; python3 fill.py; python3 stackup.py; python3 check_boards.py; python3 check_fit.py; python3 fab.py | tail -3; rm -f ../*.kicad_prl
