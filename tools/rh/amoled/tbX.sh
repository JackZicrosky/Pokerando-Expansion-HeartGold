# the Pokegear's sub-screens in skins 1, 2, 4, 5, 6: map zoomed (X), markers (Y), phone list moved, a call's menu; Default and AMOLED
cd /root/amw; export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy RTC="2026-10-24 13:23" CAPOUT=1 ROM="/mnt/d/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/source/fm_check.nds"
. ./par.sh
: > /tmp/capq
for M in ${MODES:-def am}; do for S in 1:48,44 2:128,44 3:208,44 4:48,116 5:128,116 6:208,116; do
G=${S%%:*}; T=${S#*:}
echo "cap.py $M r30.sav theme T43,161 W200 T30,180 W150 T$T W80 A W200 cap:gw${G}_skin T128,180 W150 cap:gw${G}_map X W120 cap:gw${G}_zoom X W120 Y W120 cap:gw${G}_mark B W100 T176,180 W150 D W40 cap:gw${G}_ph2 A W120 cap:gw${G}_call B W100 cap:gw${G}_ph3" >> /tmp/capq
done; done
echo CAPS $(wc -l < /tmp/capq); run; echo GS DONE $(date +%I:%M)
cp -ru /root/amw1/*_gw* /root/amw/caps/
