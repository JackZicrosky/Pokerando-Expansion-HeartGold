# the pocket list's four buttons and its back arrow pressed, held (caps bk*), on fm_check.nds
cd /root/amw; export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy RTC="2026-10-24 22:00" CAPOUT=1 ROM="/mnt/d/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/source/fm_check.nds"
. ./par.sh
: > /tmp/capq
for M in ${MODES:-am def}; do for K in back:235,175 hp:64,50 ball:190,50 stat:64,120 item:190,120; do
echo "cap.py $M r30.sav W60 fillbag:12 theme battle W900 T36,170 W150 P${K#*:} W1 cap:bk${K%%:*}_0 W1 cap:bk${K%%:*}_1 W1 cap:bk${K%%:*}_2 W1 cap:bk${K%%:*}_3 W1 cap:bk${K%%:*}_4 rel W5" >> /tmp/capq; done; done
run; cp -ru /root/amw1/*_bk* /root/amw/caps/; echo ALL DONE
