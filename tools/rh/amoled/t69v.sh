# picture 69: the pocket press with BAG pressed at other phases of the message box's blinking two-button icon (it stays
# as it is at that moment while the bag is open; off in the owner's picture)
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
cd /root/amw
export RTC="2026-10-24 03:23"
for K in ${KS:-1 2 3 4 5 6 7 8 9}; do for M in ${MODES:-def am}; do
/root/dsvenv/bin/python cap.py $M none sload:bpre_s2 theme idreset W$((735+K*5)) P40,168 W10 rel W400 waitobj:220,165 tdown:64,42 rec:px_s2_pkv$K:40 2>&1 | grep -E "Error|Trace"
done; done
P=/root/dsvenv/bin/python
# 68 and 63: the same at phases with the icon on (as in the owner's pictures)
for K in 1 2 3 4 5 6; do for M in ${MODES:-def am}; do
$P cap.py $M none sload:bpre_s2 theme idreset W$((735+K*10)) P40,168 rec:px_s2_bpi$K:60 rel W400 waitobj:220,165 2>&1 | grep -E "Error|Trace"
done; done
for K in 1 2 3 4 5 6; do for M in ${MODES:-def am}; do
$P cap.py $M none sload:bpre_rm4 theme idreset W$((735+K*10)) P40,168 W10 rel W400 waitobj:220,165 P64,42 W10 rel W400 waitobj:220,165 rec:px_rm4_bii$K:4 2>&1 | grep -E "Error|Trace"
done; done
# 70: the item used from a bag opened while the icon was off (as in the owner's picture)
for W in 774 778 782; do for M in ${MODES:-def am}; do
$P cap.py $M none sload:bpre_s2 theme idreset W$W P40,168 W10 rel W400 waitobj:220,165 P64,42 W10 rel W400 waitobj:220,165 T64,30 W30 rec:px_s2_itv$W:430 2>&1 | grep -E "Error|Trace"
done; done
echo T69V DONE
