# par.sh NAME ENV.. -- SCRIPT..   the capture commands of the scripts, 5 side by side (each its own emulator, own files)
cd /root/amw
# (own settings folder each: DeSmuME keeps the battery file there under the ROM's name, a run without a save overwrote the others')
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy RTC="2026-10-24 03:23"
run() { nice -n 15 xargs -d '\n' -P 5 -I{} timeout 900 bash -c 'export XDG_CONFIG_HOME=$(mktemp -d /tmp/capcfg.XXXXXX); mkdir -p $XDG_CONFIG_HOME/desmume; trap "rm -rf $XDG_CONFIG_HOME" EXIT; /root/dsvenv/bin/python {} 2>&1 | grep -E "WARN|Error|Trace"; [ ${PIPESTATUS[0]} = 0 ] || echo "FAILED: $(echo {} | cut -c1-90)"' < /tmp/capq; }
q() { sed -e 's#/root/dsvenv/bin/python#/root/amw/q.sh#' "$1" > /tmp/q_$$.sh; bash /tmp/q_$$.sh > /dev/null; }
