# the battle bag's screens changing, frame by frame: pocket list <-> items <-> item info, 3 kinds, 3 phases each; Default and AMOLED
cd /root/amw; export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy RTC="2026-10-24 22:00" CAPOUT=1 ROM="/mnt/d/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/source/fm_check.nds"
. ./par.sh
: > /tmp/capq
fr() { for i in 0 1 2 3 4 5 6 7 8 9 a b c d; do echo -n "W1 cap:fz$1_$i "; done; }
for M in ${MODES:-am}; do for p in 0 1 2; do for K in a:64,50 b:190,30 c:190,120; do k=${K%%:*}; T=${K#*:}
B="r30.sav W60 fillbag:12 theme battle W900 T36,170 W15$p"
echo "cap.py $M $B P$T $(fr $k${p}o) rel W80 P64,30 $(fr $k${p}i) rel W80 P235,175 $(fr $k${p}j) rel W80 P235,175 $(fr $k${p}b) rel W80" >> /tmp/capq
done; done; done
echo CAPS $(wc -l < /tmp/capq); run; echo ALL DONE $(date +%I:%M)
cp -ru /root/amw1/*_fz* /root/amw/caps/
