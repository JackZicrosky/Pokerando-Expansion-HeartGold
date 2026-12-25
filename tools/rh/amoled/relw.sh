# relw.sh : builds test.nds only (tour.nds untouched: recordings go on) and copies it to fm_check.nds; output through a file (a pipe loses it)
(timeout -k 5 500 bash -c 'MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu -u root -- bash "/mnt/d/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/source/build/amw/mk.sh"' > mkout.txt 2>&1); tr -d '\r\000' < mkout.txt | tail -5
grep -q "exit=0" mkout.txt && cp ../../test.nds ../../fm_check.nds && echo BUILT
