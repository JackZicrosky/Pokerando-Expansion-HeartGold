cd /root/amw; export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy RTC="2026-10-24 03:23"; P=/root/dsvenv/bin/python; M=${M:-am}
SRC='/mnt/d/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/source/test.nds'; mkdir -p /tmp/scr
one() { n=$1; $P scrrom.py "$SRC" /tmp/scr/$n.nds $2 > scr_$n.txt 2>&1; ( export XDG_CONFIG_HOME=/tmp/scrc_$n ROM=/tmp/scr/$n.nds; mkdir -p $XDG_CONFIG_HOME/desmume
 timeout -k 5 240 $P cap.py $M none sload:pcs$M $([ $M = id ] && echo idreset) W20 A W300 cap:sc_${n}1 A W150 cap:sc_${n}2 A W150 cap:sc_${n}3 D8 W30 A W200 cap:sc_${n}4 >> scr_$n.txt 2>&1 ); rm -f /tmp/scr/$n.nds; }
export -f one; export P SRC M
echo "${LIST:-certb:a9010100 album:6902 rank:7a0100000100 hof:c201 card:8902 alph:c90200 alphb:c80200 casino:0c030000 s252:fc00 s408:980100000000 s631:7702000000000000 s739:e302 s740:e40200000000 s662:960200000000 s165:a50000000000 s159:9f00 seal:16010000 stats:5102 tutor:8d020000000000000000 relearn:d3010000 hofa:02020000 s252b:fc00}" | tr ' ' '\n' | sed 's/:/ /' | xargs -P 5 -L 1 bash -c 'one $0 $1'
echo SCRDONE
