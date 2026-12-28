# many item list -> info -> back switches per run, at shifting phases, on fm_base.nds (lb) and fm_check.nds (lc)
cd /root/amw; export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy CAPOUT=1 RTC="2026-10-24 22:00"
D="/mnt/d/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/source"
: > /tmp/capj
fr() { for i in 5 6 7 8 9 a b; do echo -n "W1 cap:$1_$i "; done; }
for R in ${ROMS:-base:lb check:lc}; do for g in 0 1; do T=${R#*:}$g; S=""
for n in 0 1 2 3 4 5 6 7; do S="$S W$((80 + g + 2 * n % 7)) P64,30 W5 $(fr $T$n) rel W70 P235,175 W6 rel"; done
echo "cap.py am r30.sav W60 fillbag:12 theme battle W900 T36,170 W15$g T190,120 W90 $S W5#${R%%:*}" >> /tmp/capj
done; done
nice -n 15 xargs -d '\n' -P 4 -I{} bash -c 'L="{}"; export ROM="'"$D"'/fm_${L##*#}.nds" XDG_CONFIG_HOME=$(mktemp -d /tmp/capcfg.XXXXXX); mkdir -p $XDG_CONFIG_HOME/desmume; timeout 500 /root/dsvenv/bin/python ${L%#*} 2>&1 | grep -E "Error|Trace"; rm -rf $XDG_CONFIG_HOME' < /tmp/capj
cp -ru /root/amw1/*_l[bc][01][0-7]_* /root/amw/caps/; echo ALL DONE
