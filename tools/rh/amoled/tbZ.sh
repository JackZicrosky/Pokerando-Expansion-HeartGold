# the battle bag's buttons pressed, frame by frame (item left / right / bottom, arrow, back, USE, pocket)
cd /root/amw; export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy RTC="2026-10-24 22:00" CAPOUT=1 ROM="/mnt/d/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/source/fm_check.nds"
. ./par.sh
: > /tmp/capq
B="r30.sav W60 fillbag:12 theme battle W900 T36,170 W150"
fr() { for i in 1 2 3 4 5 6 7 8 9 a b c; do echo -n "W1 cap:fq$1_$i "; done; }
for M in ${MODES:-def am}; do
echo "cap.py $M $B T64,50 W100 P64,30 $(fr it)" >> /tmp/capq
echo "cap.py $M $B T64,50 W100 P190,130 $(fr ir)" >> /tmp/capq
echo "cap.py $M $B T64,50 W100 P92,172 $(fr ar)" >> /tmp/capq
echo "cap.py $M $B T64,50 W100 P235,175 $(fr bk)" >> /tmp/capq
echo "cap.py $M $B T64,50 W100 T64,30 W100 P100,172 $(fr us)" >> /tmp/capq
echo "cap.py $M $B T190,120 W100 T64,30 W100 P100,172 $(fr u4)" >> /tmp/capq
echo "cap.py $M $B T190,30 W100 P64,30 $(fr i2)" >> /tmp/capq
echo "cap.py $M $B P64,120 $(fr po)" >> /tmp/capq
done
echo CAPS $(wc -l < /tmp/capq); run; echo ALL DONE $(date +%I:%M)
cp -ru /root/amw1/*_fq* /root/amw/caps/
