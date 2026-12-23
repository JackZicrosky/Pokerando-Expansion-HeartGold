# the battle bag's pocket buttons pressed, pages off (learn.py BAG_PRESS): bagp_idle, then button 0-3 in frames a, b
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
cd /root/amw
P=/root/dsvenv/bin/python
export RTC="2026-10-24 03:23"
R='none sload:bpre_s2 theme idreset W750 P40,168 W10 rel W400 waitobj:220,165'
k=0
for T in 64,42 192,42 64,114 192,114 236,172; do
NOPAGES=1 $P cap.py am $R cap:bagp_idle tdown:$T W5 cap:bagp_${k}a W2 cap:bagp_${k}b 2>&1 | grep -E "Error|Trace"
k=$((k+1))
done
