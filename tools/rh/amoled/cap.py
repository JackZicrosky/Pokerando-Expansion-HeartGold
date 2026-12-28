# test only: capture UI screens in Default (MODE=def) or colour-id (MODE=id, uiTheme 3) mode.
# usage: cap.py MODE SAVE|none TOKENS...
#   theme      poke uiTheme (0 in def mode, 3 in id mode) into every settings copy
#   idreset    restart the palette slot log (do it right before a screen loads)
#   cap:NAME   save caps/MODE_NAME.png (+ caps/id_NAME.json: the slot log)
#   Kn / K     hold key (A B X Y L R S=start s=select U D l r) n frames; Wn wait; Tx,y touch
#   goto:x,z   walk (play.goto); nowild
import json, os, sys
sys.path.insert(0, '/mnt/d/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/source/tools/rh/test')
import play
from dsharness import Harness
SP = '/root/amw'
OUT = SP + os.environ.get('CAPOUT', '/caps')
os.makedirs(OUT, exist_ok=True)
mode, save = sys.argv[1], sys.argv[2]
cont = not save.endswith('@'); save = save.rstrip('@')      # SAVE@ = stay on the title screen
# AMOLED as in real play: saved in the game, so it is on when CONTINUE loads the field (switched on later, the field's own palette files
# keep the game's colours: the field menu with its cursor looked right in every test and wrong in play). themesav.py makes the
# SAVE_am.sav files. LATETHEME=1: the old way
# (not for a battle's savestates: the wild Pokemon must roll as in Default's, the owner's pictures: a load's frames more change it)
PROOF_ = any(a_.startswith('battle') for a_ in sys.argv) and any(a_.startswith('ssave:') for a_ in sys.argv)
if mode == 'am' and save != 'none' and not os.environ.get('LATETHEME') and not PROOF_ and os.path.exists(SP + '/' + save[:-4] + '_am.sav'): save = save[:-4] + '_am.sav'
h = Harness(os.environ.get('ROM', '/mnt/d/AI shit/Claude/Pokemon Romhack Stuff/HeartGold/source/test.nds'), None if save == 'none' else SP + '/' + save)
m = h.emu.memory.unsigned
if os.environ.get('RTC'):                       # RTC="YYYY-MM-DD HH:MM": a fixed clock (time of day, and the same RNG every run)
    from desmume.emulator import DeSmuME_Date, StartFrom
    import re
    y, mo, d, hh, mi = map(int, re.findall(r'\d+', os.environ['RTC']))
    blank = '/tmp/cap_blank_%d.sav' % os.getpid()
    if save == 'none':
        open(blank, 'wb').write(bytes([255]) * 0x80000)
    h.emu.movie.record('/tmp/cap_%d.dsm' % os.getpid(), 'rh', StartFrom.START_SRAM,
                       blank if save == 'none' else SP + '/' + save, DeSmuME_Date(y, mo, d, hh, mi, 0, 0))
h.run(600)
if save != 'none' and cont:
    h.hold('A', 4); h.run(300); h.hold('A', 4); h.run(300); h.hold('A', 4); h.run(500)
def io_regs():
    # the display registers of both engines, with the write-only ones (BG scroll...) as the game wrote them: from a
    # savestate (DeSmuME keeps every written register value there); 0x70 bytes each
    rd = lambda a, n: bytes(h.emu.memory.read(a, a + n, 1, False))[:n]
    tmp = '/tmp/cap_%d.dst' % os.getpid()
    h.emu.savestate.save_file(tmp)
    st = open(tmp, 'rb').read(); os.remove(tmp)
    out = b''
    i = -1
    for base in (0x04000000, 0x04001000):         # (the sub engine's block comes after the main one)
        live = rd(base, 0x70)
        i = st.find(live[:12], i + 1)
        out += st[i:i + 0x70] if i >= 0 else live
    return out

LOG = None
def log_addr():
    # the log is on the heap (allocated by the first id-mode palette read); its signature is also in overlay 129's code
    ram = bytes(h.emu.memory.read(0x02000000, 0x023FFFFF, 1, False))
    sig = bytes([0x44, 0x50, 0x48, 0x52, 0xBB, 0xAF, 0xB7, 0xAD])     # "RHPD", ~"RHPD"
    code = []                                  # the theme's code: overlay 129, and its loaded file (rhtheme/:
    b = ram.find(b'RHTB')                       # "RHTB", then pointers into itself)
    while b >= 0:
        f = int.from_bytes(ram[b + 4:b + 8], 'little') - 0x02000000
        if b < f < b + 0x10000:
            code.append((b, b + 0x10000))
        b = ram.find(b'RHTB', b + 1)
    i = ram.find(sig)
    while i >= 0 and (0x023D8000 <= 0x02000000 + i < 0x023E0000 or any(x <= i < y for x, y in code)):
        i = ram.find(sig, i + 1)
    return 0x02000000 + i + 4 if i >= 0 else None      # +4: the reads below expect count at LOG + 4
def party_ram():
    # main RAM with the party in a consistent state: the game may be in the middle of editing a Pokemon when the
    # frame ends (decrypted, checksum not yet redone): a frame more at a time, up to 30
    import struct
    def crypt_(buf, seed):
        out = bytearray(buf); x = seed
        for i in range(0, len(buf), 2):
            x = (x * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
            struct.pack_into('<H', out, i, struct.unpack_from('<H', buf, i)[0] ^ (x >> 16))
        return out
    for _ in range(30):
        ram = bytearray(h.emu.memory.read(0x02000000, 0x023FFFFF, 1, False))
        pat = struct.pack('<I', 6); i = ram.find(pat)
        while 0 <= i < len(ram) - 8 - 236:
            cnt = struct.unpack_from('<I', ram, i + 4)[0]
            if 1 <= cnt <= 6 and i % 4 == 0:
                o = i + 8
                pid, _, chk = struct.unpack_from('<IHH', ram, o)
                if pid and sum(struct.unpack('<64H', crypt_(ram[o + 8:o + 136], chk))) & 0xFFFF == chk:
                    return ram
            i = ram.find(pat, i + 1)
        h.run(1)
    return ram
SIG = [None]
def sig_addr():
    # gRhScreenSig ("RHSG"): in the AMOLED theme's code file, loaded onto the heap (rhtheme/): found once per load
    if SIG[0] is not None and bytes(h.emu.memory.read(SIG[0], SIG[0] + 3, 1, False))[:4] == b'RHSG':
        return SIG[0]
    ram = bytes(h.emu.memory.read(0x02000000, 0x023FFFFF, 1, False)); j = ram.find(b'RHSG')
    SIG[0] = 0x02000000 + j if j >= 0 else None
    return SIG[0]
PENDING_NOPAGES = [False]
def apply_nopages():
    a = sig_addr() if PENDING_NOPAGES[0] else None
    if a is not None:
        for i, v in enumerate((0x45474150).to_bytes(4, 'little')):
            h.emu.memory.write_byte(a + 16 + i, v)
        PENDING_NOPAGES[0] = False
    if PENDING_DBG[0] is not None:                # (dbg: before the theme's code is loaded - set once it is)
        a = sig_addr()
        if a is not None:
            for i_, v_ in enumerate(PENDING_DBG[0].to_bytes(4, 'little')):
                h.emu.memory.write_byte(a + 20 + i_, v_)
            PENDING_DBG[0] = None
PENDING_DBG = [None]
for k in sys.argv[3:]:
    apply_nopages()
    if k == 'theme':
        for a in play.find_all_rh_settings(h.emu.memory):
            h.emu.memory.write_byte(a + 213, {'id': 3, 'am': 2}.get(mode, 0))
        if mode == 'am' and os.environ.get('NOPAGES'):          # (the captures learn.py reads: no screen pages)
            PENDING_NOPAGES[0] = True                            # (once the theme's code is loaded: next token)
    elif k == 'themeoff':                         # as the Options menu sets it
        for a in play.find_all_rh_settings(h.emu.memory): h.emu.memory.write_byte(a + 213, 0)
    elif k.startswith('bob:'):                    # bob:N  battle: until the player's HP box (it bobs, 36 frames) has just come to height N (its sprites' top line) with the message icon lit
        u_ = h.emu.memory.unsigned; pv_ = None; seen_ = {}
        for i_ in range(700):
            ys_ = [u_.read_short(0x07000000 + 8 * q_) & 255 for q_ in range(128) if u_.read_short(0x07000000 + 8 * q_) & 0x300 != 0x200 and 128 <= u_.read_short(0x07000002 + 8 * q_) & 511 < 250]
            y_ = min([v_ for v_ in ys_ if 80 <= v_ <= 110] or [0]); lit_ = u_.read_short(0x05000000 + 376) & 0x7FFF != u_.read_short(0x05000000 + 374) & 0x7FFF; seen_[y_] = seen_.get(y_, 0) + 1
            if lit_ and y_ == int(k[4:].rstrip('d')) and pv_ is not None and (pv_ > y_ if k[-1] == 'd' else pv_ != y_): break
            pv_ = y_; h.run(1)
        else: print('WARN bob', seen_)
    elif k == 'iconon':                           # battle: until the message box's blinking icon has just been lit (entry 188 no more the box's, 187); the owner's pictures of presses have it lit
        rp_ = lambda i_: h.emu.memory.unsigned.read_short(0x05000000 + 2 * i_) & 0x7FFF
        was_ = True
        for i_ in range(140):
            on_ = rp_(188) != rp_(187)
            if on_ and not was_: break
            was_ = on_; h.run(1)
        else: print('WARN icon never lit')
    elif k == 'idreset':
        a = log_addr()
        if a is not None:
            for i in range(4): h.emu.memory.write_byte(a + 4 + i, 0)
    elif k.startswith('cap:'):
        n = k[4:]
        if mode == 'am' and os.path.exists('%s/id_%s.json' % (OUT, n)):
            # wait (up to 2 s) for the screen the colour-id capture saw (same fingerprint): the runs drift apart
            want = json.load(open('%s/id_%s.json' % (OUT, n))).get('sig')
            for _ in range(120):
                j = sig_addr()
                if want is None or j is None or h.emu.memory.unsigned.read_long(j + 4) == want:
                    break
                h.run(1)
            else:
                print('WARN', n, 'screen never matched the id capture')
        h.emu.screenshot().save('%s/%s_%s.png' % (OUT, mode, n))
        if mode in ('id', 'am') or n.startswith('st') or os.environ.get('CAPOUT'):   # registers, palettes, OAM, BG + OBJ VRAM (dsrender.py)
            rd = lambda a, n: bytes(h.emu.memory.read(a, a + n, 1, False))[:n]
            open('%s/%s_%s.vram2' % (OUT, mode, n), 'wb').write(io_regs() + rd(0x05000000, 0x800)
                + rd(0x07000000, 0x800) + rd(0x06000000, 0x80000) + rd(0x06200000, 0x20000) + rd(0x06400000, 0x40000) + rd(0x06600000, 0x20000))
        a = log_addr() if mode == 'id' else None
        if a is not None:
            rd = lambda o: m[a+o] | (m[a+o+1] << 8)
            cnt = rd(4) | rd(6) << 16
            j = sig_addr()
            sig = h.emu.memory.unsigned.read_long(j + 4) if j is not None else None
            json.dump({'sig': sig, 'count': cnt, 'narc': [rd(8 + 2*i) for i in range(64)], 'file': [rd(136 + 2*i) for i in range(64)], 'ctx': [rd(264 + 2*i) for i in range(64)]},
                      open('%s/id_%s.json' % (OUT, n), 'w'))
            if cnt > 64: print('WARN', n, 'slots', cnt)
    elif k.startswith('give4:'):                 # give4:MOVE  every RAM party copy: first Pokemon's empty 4th move slot gets MOVE
        import struct
        mv = int(k[6:])
        ram = party_ram()
        def crypt(buf, seed):
            out = bytearray(buf); x = seed
            for i in range(0, len(buf), 2):
                x = (x * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
                v = struct.unpack_from('<H', buf, i)[0] ^ (x >> 16)
                struct.pack_into('<H', out, i, v)
            return out
        ORDER = ['ABCD','ABDC','ACBD','ACDB','ADBC','ADCB','BACD','BADC','BCAD','BCDA','BDAC','BDCA',
                 'CABD','CADB','CBAD','CBDA','CDAB','CDBA','DABC','DACB','DBAC','DBCA','DCAB','DCBA']
        pat = struct.pack('<I', 6); n = 0; i = ram.find(pat)
        while 0 <= i < len(ram) - 8 - 236:
            cnt = struct.unpack_from('<I', ram, i + 4)[0]
            if 1 <= cnt <= 6 and i % 4 == 0:
                o = i + 8
                pid, _, chk = struct.unpack_from('<IHH', ram, o)
                d = crypt(ram[o + 8:o + 136], chk); enc = True
                if sum(struct.unpack('<64H', d)) & 0xFFFF != chk and sum(struct.unpack('<64H', ram[o + 8:o + 136])) & 0xFFFF == chk:
                    d = bytearray(ram[o + 8:o + 136]); enc = False      # (the game has it decrypted right now)
                if sum(struct.unpack('<64H', d)) & 0xFFFF == chk and pid != 0:
                    order = ORDER[((pid >> 13) & 31) % 24]
                    b = order.index('B') * 32
                    moves = struct.unpack_from('<4H', d, b)
                    if moves[3] == 0 and moves[0] != 0:
                        struct.pack_into('<H', d, b + 6, mv); d[b + 8 + 3] = 20
                        chk2 = sum(struct.unpack('<64H', d)) & 0xFFFF
                        struct.pack_into('<H', ram, o + 6, chk2)
                        ram[o + 8:o + 136] = crypt(d, chk2) if enc else d
                        for j in range(o + 6, o + 136): h.emu.memory.write_byte(0x02000000 + j, ram[j])
                        n += 1
                    print('give4 party at', hex(0x02000000 + i), 'moves', moves)
            i = ram.find(pat, i + 1)
        print('give4 patched', n)
    elif k.startswith('setmon:'):                # setmon:HP,ATK,DEF,SPE,SPA,SPD[,PP1]  every RAM party copy: the first
        import struct                             # Pokemon's current HP and stats (and its first move's PP)
        vals = [int(v) for v in k[7:].split(',')]
        ram = party_ram()
        def crypt(buf, seed):
            out = bytearray(buf); x = seed
            for i in range(0, len(buf), 2):
                x = (x * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
                struct.pack_into('<H', out, i, struct.unpack_from('<H', buf, i)[0] ^ (x >> 16))
            return out
        ORDER = ['ABCD','ABDC','ACBD','ACDB','ADBC','ADCB','BACD','BADC','BCAD','BCDA','BDAC','BDCA',
                 'CABD','CADB','CBAD','CBDA','CDAB','CDBA','DABC','DACB','DBAC','DBCA','DCAB','DCBA']
        pat = struct.pack('<I', 6); n = 0; i = ram.find(pat)
        while 0 <= i < len(ram) - 8 - 236:
            cnt = struct.unpack_from('<I', ram, i + 4)[0]
            if 1 <= cnt <= 6 and i % 4 == 0:
                o = i + 8
                pid, _, chk = struct.unpack_from('<IHH', ram, o)
                d = crypt(ram[o + 8:o + 136], chk); enc = True
                if sum(struct.unpack('<64H', d)) & 0xFFFF != chk and sum(struct.unpack('<64H', ram[o + 8:o + 136])) & 0xFFFF == chk:
                    d = bytearray(ram[o + 8:o + 136]); enc = False      # (the game has it decrypted right now)
                if sum(struct.unpack('<64H', d)) & 0xFFFF == chk and pid != 0:
                    ext = crypt(ram[o + 136:o + 236], pid) if enc else bytearray(ram[o + 136:o + 236])
                    struct.pack_into('<H', ext, 6, vals[0])                     # current HP
                    for j, v in enumerate(vals[1:6]):
                        struct.pack_into('<H', ext, 10 + 2 * j, v)             # attack, defense, speed, sp. atk, sp. def
                    ram[o + 136:o + 236] = crypt(ext, pid) if enc else ext
                    if len(vals) > 6:
                        b = ORDER[((pid >> 13) & 31) % 24].index('B') * 32
                        d[b + 8] = vals[6]
                        chk2 = sum(struct.unpack('<64H', d)) & 0xFFFF
                        struct.pack_into('<H', ram, o + 6, chk2)
                        ram[o + 8:o + 136] = crypt(d, chk2) if enc else d
                    for j in range(o + 6, o + 236): h.emu.memory.write_byte(0x02000000 + j, ram[j])
                    n += 1
            i = ram.find(pat, i + 1)
        print('setmon patched', n)
    elif k.startswith('fillbag'):                # fillbag[:QTY]  every RAM copy of the bag: many items in every pocket (found by
        import struct                             # the Potion x1 and the distance to the key items, whichever sizes the build has)
        qty = int(k[8:] or 12); ram = party_ram(); n = 0
        NI, NK, NT, NM, NMED, NB, NBL, NBT = (245, 92, 101, 12, 40, 64, 26, 30)      # (constants/item.h ITEM_POCKET_EXPANSION)
        size = [NI, NK, NT, NM, NMED, NB, NBL, NBT]; off = [4 * sum(size[:j]) for j in range(8)]
        fill = [[*range(68, 78), 78, 79, 80, 81, 82, 83, 84, 85, *range(213, 235)], None, [*range(328, 368)], [*range(137, 149)],
                [*range(17, 52)], [*range(149, 189)], [*range(1, 17)], [*range(55, 65)]]
        want = struct.pack('<4H', 17, 1, 0, 0); i = ram.find(want)
        while i >= 0:
            b = i - off[4]
            key = struct.unpack_from('<HH', ram, b + off[1]) if b >= 0 else (0, 0)
            if i % 4 == 0 and key[0] >= 400 and key[1] == 1 and not any(ram[b:b + 8]):
                for j, ids in enumerate(fill):
                    for x, it in enumerate((ids or [])[:size[j]]):
                        q = 1 if j == 2 else (999 if x == 1 else qty if x % 3 else 1)
                        for z, by in enumerate(struct.pack('<HH', it, q)): h.emu.memory.write_byte(0x02000000 + b + off[j] + 4 * x + z, by)
                n += 1
            i = ram.find(want, i + 1)
        print('fillbag patched', n, 'copies')
    elif k.startswith('setnature:'):             # setnature:N  every RAM party copy: the first Pokemon gets nature N
        import struct                             # (personality % 25): a personality with the same gender byte, ability
        want = int(k[10:])                        # bit and block order, not shiny; the battle stats re-encrypted with it
        ram = party_ram()
        def crypt(buf, seed):
            out = bytearray(buf); x = seed
            for i in range(0, len(buf), 2):
                x = (x * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
                struct.pack_into('<H', out, i, struct.unpack_from('<H', buf, i)[0] ^ (x >> 16))
            return out
        ORDER = ['ABCD','ABDC','ACBD','ACDB','ADBC','ADCB','BACD','BADC','BCAD','BCDA','BDAC','BDCA',
                 'CABD','CADB','CBAD','CBDA','CDAB','CDBA','DABC','DACB','DBAC','DBCA','DCAB','DCBA']
        pat = struct.pack('<I', 6); n = 0; i = ram.find(pat)
        while 0 <= i < len(ram) - 8 - 236:
            cnt = struct.unpack_from('<I', ram, i + 4)[0]
            if 1 <= cnt <= 6 and i % 4 == 0:
                o = i + 8
                pid, _, chk = struct.unpack_from('<IHH', ram, o)
                d = crypt(ram[o + 8:o + 136], chk); enc = True
                if sum(struct.unpack('<64H', d)) & 0xFFFF != chk and sum(struct.unpack('<64H', ram[o + 8:o + 136])) & 0xFFFF == chk:
                    d = bytearray(ram[o + 8:o + 136]); enc = False      # (the game has it decrypted right now)
                if sum(struct.unpack('<64H', d)) & 0xFFFF == chk and pid != 0:
                    a = ORDER[((pid >> 13) & 31) % 24].index('A') * 32
                    otid = struct.unpack_from('<I', d, a + 4)[0]
                    keep = 0x0003E0FF                     # gender byte (0-7), ability bit (0), block order (13-17)
                    new = None
                    for v in range(1 << 15):
                        cand = (pid & keep) | (v & 0x1F) << 8 | (v >> 5) << 18
                        if cand % 25 == want and ((cand >> 16) ^ (cand & 0xFFFF) ^ (otid >> 16) ^ (otid & 0xFFFF)) >= 8:
                            new = cand; break
                    if new is not None:
                        ext = crypt(ram[o + 136:o + 236], pid) if enc else bytearray(ram[o + 136:o + 236])
                        struct.pack_into('<I', ram, o, new)
                        ram[o + 136:o + 236] = crypt(ext, new) if enc else ext
                        for j in range(o, o + 236): h.emu.memory.write_byte(0x02000000 + j, ram[j])
                        n += 1
            i = ram.find(pat, i + 1)
        print('setnature patched', n)
    elif k.startswith('pkset:'):                 # pkset:BLOCK,OFFSET,HEXBYTES  every RAM party copy: bytes of the first
        import struct                             # Pokemon's block A-D (decrypted), checksum and encryption redone
        blk, off, hx = k[6:].split(',')
        val = bytes.fromhex(hx); off = int(off, 16)
        ram = party_ram()
        def crypt(buf, seed):
            out = bytearray(buf); x = seed
            for i in range(0, len(buf), 2):
                x = (x * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
                struct.pack_into('<H', out, i, struct.unpack_from('<H', buf, i)[0] ^ (x >> 16))
            return out
        ORDER = ['ABCD','ABDC','ACBD','ACDB','ADBC','ADCB','BACD','BADC','BCAD','BCDA','BDAC','BDCA',
                 'CABD','CADB','CBAD','CBDA','CDAB','CDBA','DABC','DACB','DBAC','DBCA','DCAB','DCBA']
        pat = struct.pack('<I', 6); n = 0; i = ram.find(pat)
        while 0 <= i < len(ram) - 8 - 236:
            cnt = struct.unpack_from('<I', ram, i + 4)[0]
            if 1 <= cnt <= 6 and i % 4 == 0:
                o = i + 8
                pid, _, chk = struct.unpack_from('<IHH', ram, o)
                d = crypt(ram[o + 8:o + 136], chk); enc = True
                if sum(struct.unpack('<64H', d)) & 0xFFFF != chk and sum(struct.unpack('<64H', ram[o + 8:o + 136])) & 0xFFFF == chk:
                    d = bytearray(ram[o + 8:o + 136]); enc = False      # (the game has it decrypted right now)
                if sum(struct.unpack('<64H', d)) & 0xFFFF == chk and pid != 0:
                    b = ORDER[((pid >> 13) & 31) % 24].index(blk) * 32
                    d[b + off:b + off + len(val)] = val
                    chk2 = sum(struct.unpack('<64H', d)) & 0xFFFF
                    struct.pack_into('<H', ram, o + 6, chk2)
                    ram[o + 8:o + 136] = crypt(d, chk2) if enc else d
                    for j in range(o + 6, o + 136): h.emu.memory.write_byte(0x02000000 + j, ram[j])
                    n += 1
            i = ram.find(pat, i + 1)
        print('pkset patched', n)
    elif k.startswith('party6:'):                # party6:SPECIES/ITEM/BALL[/HP];...  every RAM party copy: the first
        import struct                             # Pokemon cloned into slots 1-6 (count 6), each with its species,
        specs = [tuple(int(x) for x in e.split('/')) for e in k[7:].split(';')]   # held item, Poke Ball (current HP)
        ram = party_ram()
        def crypt(buf, seed):
            out = bytearray(buf); x = seed
            for i in range(0, len(buf), 2):
                x = (x * 0x41C64E6D + 0x6073) & 0xFFFFFFFF
                struct.pack_into('<H', out, i, struct.unpack_from('<H', buf, i)[0] ^ (x >> 16))
            return out
        ORDER = ['ABCD','ABDC','ACBD','ACDB','ADBC','ADCB','BACD','BADC','BCAD','BCDA','BDAC','BDCA',
                 'CABD','CADB','CBAD','CBDA','CDAB','CDBA','DABC','DACB','DBAC','DBCA','DCAB','DCBA']
        pat = struct.pack('<I', 6); n = 0; i = ram.find(pat)
        while 0 <= i < len(ram) - 8 - 236 * 6:
            cnt = struct.unpack_from('<I', ram, i + 4)[0]
            if 1 <= cnt <= 6 and i % 4 == 0:
                o = i + 8
                pid, _, chk = struct.unpack_from('<IHH', ram, o)
                d = crypt(ram[o + 8:o + 136], chk); enc = True
                if sum(struct.unpack('<64H', d)) & 0xFFFF != chk and sum(struct.unpack('<64H', ram[o + 8:o + 136])) & 0xFFFF == chk:
                    d = bytearray(ram[o + 8:o + 136]); enc = False      # (the game has it decrypted right now)
                if sum(struct.unpack('<64H', d)) & 0xFFFF == chk and pid != 0:
                    ext = crypt(ram[o + 136:o + 236], pid) if enc else bytearray(ram[o + 136:o + 236])
                    order = ORDER[((pid >> 13) & 31) % 24]
                    A, D = order.index('A') * 32, order.index('D') * 32
                    for slot, e in enumerate(specs[:6]):
                        dd = bytearray(d); ee = bytearray(ext)
                        struct.pack_into('<H', dd, A, e[0]); struct.pack_into('<H', dd, A + 2, e[1])
                        dd[D + 0x1B] = e[2] if e[2] <= 16 else 4; dd[D + 0x1E] = e[2]
                        if len(e) > 3: struct.pack_into('<H', ee, 6, e[3])
                        if len(e) > 4:            # (SPECIES/ITEM/BALL/HP/MOVE1[/MOVE2..]: its moves, 10 PP each)
                            B = order.index('B') * 32; mv = (list(e[4:8]) + [0] * 4)[:4]
                            struct.pack_into('<4H', dd, B, *mv); struct.pack_into('<4B', dd, B + 8, *[10 if x else 0 for x in mv])
                        c2 = sum(struct.unpack('<64H', dd)) & 0xFFFF
                        q = o + slot * 236
                        struct.pack_into('<IHH', ram, q, pid, struct.unpack_from('<H', ram, o + 4)[0], c2)
                        ram[q + 8:q + 136] = crypt(dd, c2) if enc else dd
                        ram[q + 136:q + 236] = crypt(ee, pid) if enc else ee
                    struct.pack_into('<I', ram, i + 4, min(6, len(specs)))
                    for j in range(i + 4, o + 236 * 6): h.emu.memory.write_byte(0x02000000 + j, ram[j])
                    n += 1
                    i += 236 * 6
            i = ram.find(pat, i + 1)
        print('party6 patched', n)
    elif k.startswith('rec:'):                   # rec:NAME[:FRAMES[:INPUT]]  every frame for FRAMES frames (default 300 = 5 s)
        # INPUT (held for the first 6 frames): a key (A B X Y U D l r S s L R) or Tx_y (touch). Frames identical to an
        # earlier one of the same recording are stored once; index.json gives the stored frame of every frame.
        import hashlib
        parts = k.split(':'); name = parts[1]; nfr = int(parts[2]) if len(parts) > 2 else 300
        inp = parts[3] if len(parts) > 3 else None
        d = '%s/rec/%s_%s' % (SP, mode, name); os.makedirs(d, exist_ok=True)
        seen = {}; index = []; pal = []
        # (the game's main loop: how often it ran, compare the themes with rate.py)
        lps_ = [0] * nfr; lpi_ = [0]
        def lpc_(a2_, s2_): lps_[lpi_[0]] += 1; return 0
        h.emu.memory.register_exec(0x2000dac, lpc_)
        for fi in range(nfr):
            lpi_[0] = fi
            if inp and fi == 0:
                if inp[0] == 'T':
                    x, y = inp[1:].split('_'); h.emu.input.touch_set_pos(int(x), int(y))
                else:
                    h.emu.input.keypad_add_key(__import__('desmume.controls', fromlist=['keymask']).keymask(__import__('dsharness').KEYMAP[inp]))
            if inp and fi == 6:
                if inp[0] == 'T':
                    h.emu.input.touch_release()
                else:
                    h.emu.input.keypad_rm_key(__import__('desmume.controls', fromlist=['keymask']).keymask(__import__('dsharness').KEYMAP[inp]))
            h.run(1)
            img = h.emu.screenshot()
            hs = hashlib.md5(img.tobytes()).hexdigest()
            if hs not in seen:
                seen[hs] = 'f%03d.png' % fi; img.save(d + '/' + seen[hs])
            index.append(seen[hs])
            pal.append([h.emu.memory.unsigned.read_short(0x05000000 + 2 * q) for q in (3, 0x203, 0x103, 0x303, 615, 743)] + [int.from_bytes(bytes(h.emu.memory.read(0x400006C, 0x400006D, 1, False))[:2], 'little'), int.from_bytes(bytes(h.emu.memory.read(0x400106C, 0x400106D, 1, False))[:2], 'little')])
        h.emu.memory.register_exec(0x2000dac, None)
        j = sig_addr() if mode == 'am' else None      # the screen fingerprint and the last page shown (a match: equal)
        sg = [h.emu.memory.unsigned.read_long(j + 4 * q) for q in (1, 2)] if j else None
        json.dump({'mode': mode, 'input': inp, 'frames': index, 'sig': sg, 'pal': pal, 'loops': lps_}, open(d + '/index.json', 'w'))
        print('rec', name, nfr, 'frames', len(seen), 'distinct')
    elif k.startswith('recseq:'):                # recseq:NAME:FRAMES:t=IN,t=IN,...  record FRAMES frames; at frame t press IN
        # (a key A B X Y U D l r S s L R, or Tx_y touch) for 6 frames - the lag benchmark (lagbench.sh / lagbench.py)
        import hashlib
        parts = k.split(':', 3); name = parts[1]; nfr = int(parts[2])
        ev = {}
        for it in (parts[3].split(',') if len(parts) > 3 and parts[3] else []):
            t_, inp_ = it.split('='); ev[int(t_)] = inp_
        d = '%s/rec/%s_%s' % (SP, mode, name); os.makedirs(d, exist_ok=True)
        seen = {}; index = []; held = None; rel_at = -1
        km = __import__('desmume.controls', fromlist=['keymask']).keymask; KM = __import__('dsharness').KEYMAP
        for fi in range(nfr):
            if fi in ev:
                inp = ev[fi]
                if inp[0] == 'T':
                    x, y = inp[1:].split('_'); h.emu.input.touch_set_pos(int(x), int(y))
                else:
                    h.emu.input.keypad_add_key(km(KM[inp]))
                held = inp; rel_at = fi + 6
            if fi == rel_at and held:
                if held[0] == 'T':
                    h.emu.input.touch_release()
                else:
                    h.emu.input.keypad_rm_key(km(KM[held]))
                held = None
            h.run(1)
            img = h.emu.screenshot()
            hs = hashlib.md5(img.tobytes()).hexdigest()
            if hs not in seen:
                seen[hs] = 'f%04d.png' % fi; img.save(d + '/' + seen[hs])
            index.append(seen[hs])
        json.dump({'mode': mode, 'frames': index, 'events': ev}, open(d + '/index.json', 'w'))
        print('recseq', name, nfr, 'frames', len(seen), 'distinct')
    elif k.startswith('ssave:'):                 # ssave:NAME / sload:NAME  emulator savestate (scratchpad/NAME.dst)
        h.emu.savestate.save_file(SP + '/' + k[6:] + '.dst')
    elif k.startswith('sload:'):
        n = SP + '/' + k[6:]                      # (AMOLED has its own battle states, made with the theme on: its code does not fit in a running battle)
        h.emu.savestate.load_file(n + ('_am' if mode != 'def' and os.path.exists(n + '_am.dst') else '') + '.dst'); h.run(1)
    elif k.startswith('goto:'):
        x, z = k[5:].split(','); play.goto(h, m, int(x), int(z))
    elif k == 'nowild':
        play.NO_WILD = True
    elif k == 'battle' or k.startswith('battle:'):                          # Route 30 grass: walk until a wild battle starts
        if mode != 'def':
            for a in play.find_all_rh_settings(h.emu.memory): h.emu.memory.write_byte(a + 213, {'id': 3, 'am': 2}[mode])
        play.goto(h, m, 554, 331)
        subregs = lambda: bytes(h.emu.memory.read(0x04001008, 0x0400100F, 1, False))[:8] + bytes([h.emu.memory.unsigned.read_byte(0x04001001), h.emu.memory.unsigned.read_byte(0x0400106C)])
        field = subregs()
        def in_battle():
            if mode != 'def': return subregs() != field            # (the colours below are Default's)
            img = h.emu.screenshot().convert('RGB')
            r, g, b = img.getpixel((8, 300)); r2, g2, b2 = img.getpixel((232, 220))
            return not (g > 150 and r < 100) and not (r2 > 150 and g2 > 150 and b2 > 150)
        fixed = int(k[7:]) if ':' in k else 0       # (battle:N: exactly N steps, as Default's run counted)
        for i in range(fixed or (0 if in_battle() else 120)):
            h.hold('U' if i % 2 == 0 else 'D', 16); h.run(4)
            if not fixed and in_battle(): break
        print('battle steps', i + 1 if not in_battle() or True else 0)
    elif k.startswith('steps:'):                  # steps:N  Route 30 grass: N steps up/down (the walk 'battle' made)
        play.goto(h, m, 554, 331)
        for i in range(int(k[6:])):
            h.hold('U' if i % 2 == 0 else 'D', 16); h.run(4)
    elif k[0] == 'P':                             # Px,y: touch and stay pressed (button pressed look)
        x, y = k[1:].split(',')
        h.emu.input.touch_set_pos(int(x), int(y)); h.run(6)
    elif k.startswith('tdown:'):                  # tdown:x,y  touch and stay pressed, no frames run
        x, y = k[6:].split(','); h.emu.input.touch_set_pos(int(x), int(y))
    elif k.startswith('trace:'):                 # trace:N:IDX[,IDX..]  N frames: palette RAM, the game's unfaded / faded buffer
        # value of each palette entry (gRhBufs, src/rh_theme.c; address from build/linked.o) and the theme's page
        parts = k.split(':'); nfr = int(parts[1]); idxs = [int(x) for x in parts[2].split(',')]
        BUFS = int(open(SP + '/bufs.txt').read(), 16); rd16 = h.emu.memory.unsigned.read_short; rd32 = h.emu.memory.unsigned.read_long
        sbf = {0: 0, 1: 2, 2: 1, 3: 3}
        for fi in range(nfr):
            h.run(1)
            j = sig_addr(); row = []
            for ix in idxs:
                v = [rd16(0x05000000 + 2 * ix)]
                for b in range(24):
                    u, f_, sz, bid, pd = (rd32(BUFS + 20 * b + 4 * q) for q in range(5))
                    if u and bid == sbf[ix >> 8] and (ix & 255) * 2 < sz and 0x02000000 <= pd < 0x02400000 and rd32(pd + bid * 20) == u:
                        v += [rd16(u + 2 * (ix & 255)), rd16(f_ + 2 * (ix & 255))]; break
                row.append('/'.join('%04x' % x for x in v))
            print('trace', fi, ' '.join(row), ('%08x/%08x' % (rd32(j + 4), rd32(j + 8))) if j else '-')
    elif k.startswith('watch:'):                 # watch:N:ADDR[,ADDR..]  N frames: 16-bit words, printed when they change, with the page
        ps_ = k.split(':'); ad_ = [int(x, 16) for x in ps_[2].split(',')]; la_ = None; j = sig_addr()
        for fi in range(int(ps_[1])):
            h.run(1); r_ = h.emu.memory.unsigned
            v_ = (['%04x' % r_.read_short(x) for x in ad_], '%08x/%08x' % (r_.read_long(j + 4), r_.read_long(j + 8)) if j else '-')
            if v_ != la_: print('watch', fi, ' '.join(v_[0]), v_[1])
            la_ = v_
    elif k.startswith('loop:'):                  # loop:N[:ADDR]  N frames: scanline at each step of the game's main loop (and writes to ADDR)
        q_ = k.split(':'); ev = []; vc = lambda: h.emu.memory.unsigned.read_short(0x04000006)
        pts = {0x2000dac: 'top', 0x2000dd8: 'app', 0x2000de8: 'tasks', 0x2000df4: 'tasksend', 0x2000e1a: 'wait', 0x2000e2a: 'woke', 0x2000e2e: 'oam', 0x2000e32: 'pal', 0x2000e3c: 'vcb', 0x2000e46: 'vwait'}
        for ad_, nm_ in pts.items(): h.emu.memory.register_exec(ad_, lambda a_, s_, nm_=nm_: ev.append('%s@%d' % (nm_, vc())) or 0)
        if len(q_) > 2: h.emu.memory.register_write(int(q_[2], 16), lambda a_, s_: ev.append('WRITE@%d' % vc()) or 0, 2)
        for fi in range(int(q_[1])):
            ev.clear(); h.run(1); print('loop', fi, ' '.join(ev))
        for ad_ in pts: h.emu.memory.register_exec(ad_, None)
        if len(q_) > 2: h.emu.memory.register_write(int(q_[2], 16), None, 2)
    elif k.startswith('parts:'):                 # parts:N:NAME=ADDR[,..]  N frames: scanlines from entry to return of each function
        q_ = k.split(':'); ev = []; vc = lambda: h.emu.memory.unsigned.read_short(0x04000006); seen_ = set()
        def ent_(a_, s_, nm_):
            lr_ = h.emu.memory.register_arm9.lr & ~1
            r_ = h.emu.memory.register_arm9
            ev.append('%s(%x,%x)@%d' % (nm_, r_.r0, r_.r1, vc()))
            if lr_ not in seen_:
                seen_.add(lr_); h.emu.memory.register_exec(lr_, lambda a2_, s2_: ev.append('ret@%d' % vc()) or 0)
            return 0
        for it_ in q_[2].split(','):
            nm_, ad_ = it_.split('='); h.emu.memory.register_exec(int(ad_, 16) & ~1, lambda a_, s_, nm_=nm_: ent_(a_, s_, nm_))
        for fi in range(int(q_[1])):
            ev.clear(); h.run(1); print('parts', fi, ' '.join(ev))
    elif k.startswith('undo:'):                  # undo:N:IDX,..  N frames: palette RAM and the theme's saved game colours of index patches (printed on change)
        q_ = k.split(':'); idx_ = [int(x) for x in q_[2].split(',')]; last_ = None
        ram_ = b''.join(bytes(h.emu.memory.read(0x02000000 + z_ * 0x10000, 0x02010000 + z_ * 0x10000, 1, False))[:65536] for z_ in range(64)); import struct as st_
        w_ = st_.unpack('<%dI' % (len(ram_) // 4), ram_); hit_ = []
        for a_ in range(3000, len(w_) - 3000):
            if w_[a_] >> 16 & 0x3FF == idx_[0] and w_[a_] >> 26 in (0, 16) and all(w_[a_ + z_] >> 16 & 0x3FF == idx_[z_] and w_[a_ + z_] >> 26 in (0, 16) for z_ in range(len(idx_))) and any(w_[a_ + z_] >> 30 == 1 for z_ in range(len(idx_))):
                for n_ in range(len(idx_), 1025):
                    if w_[a_ - n_] >> 16 == idx_[0] and w_[a_ - n_ + 1] >> 16 == idx_[1]: hit_.append((a_, n_)); break
        print('undo lists', [(hex(0x02000000 + 4 * a_), n_) for a_, n_ in hit_])
        for fi in range(int(q_[1])):
            h.run(1); r_ = h.emu.memory.unsigned
            v_ = ' '.join('%04x' % r_.read_short(0x05000000 + 2 * x) for x in idx_) + ' | ' + ' / '.join(' '.join('%08x' % r_.read_long(0x02000000 + 4 * (a_ - n_ + z_)) for z_ in range(len(idx_))) for a_, n_ in hit_)
            if v_ != last_: print('undo', fi, v_); last_ = v_
    elif k == 'left':                             # page parts left out for lack of heap so far (count, bytes), the system heap free now
        j = sig_addr()
        if j: v_ = h.emu.memory.unsigned.read_long(j + 36 + 32); print('left', v_ & 255, 'parts', v_ >> 8, 'bytes; heap free', h.emu.memory.unsigned.read_long(j + 12), 'page %08x' % h.emu.memory.unsigned.read_long(j + 8))
    elif k.startswith('vp:'):                    # vp:N  N frames: the probes: line ThemeTask's pass last ran at, its count; line of the game's sprite copy
        j = sig_addr(); r_ = h.emu.memory.unsigned.read_long; b_ = 36
        for fi in range(int(k[3:])):
            h.run(1); v_ = [r_(j + b_ + 4 * q) for q in (12, 13, 14, 15)]
            print('vp', fi, 'pass@%d n%d' % (v_[1] & 0xFFFF, v_[1] >> 16), 'copy@%d' % (v_[0] & 0x1FF), 'change@%d' % (v_[2] & 0x1FF), 'shown@%d' % (v_[3] & 0x1FF), 'pal@%x undo@%x' % (r_(j + b_ + 28), r_(j + b_ + 36)), '%08x/%08x' % (r_(j + 4), r_(j + 8)))
    elif k.startswith('kdown:') or k.startswith('kup:'):   # kdown:X / kup:X  key pressed / released, no frames run
        km_ = __import__('desmume.controls', fromlist=['keymask']).keymask(__import__('dsharness').KEYMAP[k.split(':')[1]])
        (h.emu.input.keypad_add_key if k.startswith('kdown') else h.emu.input.keypad_rm_key)(km_)
    elif k == 'rel0':                             # touch released, no frames run
        h.emu.input.touch_release()
    elif k == 'tup':                              # release the touch, no frames run
        h.emu.input.touch_release()
    elif k == 'trel':                           # the touch let go, no frames run
        h.emu.input.touch_release()
    elif k == 'rel':
        h.emu.input.touch_release(); h.run(20)
    elif k.startswith('paldump:'):              # paldump:NAME  all 4 palette RAMs (2 KB) -> caps/NAME.pal
        open('%s/%s.pal' % (OUT, k[8:]), 'wb').write(bytes(m[0x05000000 + i] for i in range(0x800)))
    elif k == 'memuse':                           # highest non-zero byte below overlay 129, in 4 KB steps
        ram = bytes(h.emu.memory.read(0x02300000, 0x023D7FFF, 1, False))
        top = max((i for i in range(0, len(ram), 4096) if any(ram[i:i + 4096])), default=0)
        free = 0
        for i in range(len(ram) - 4096, -1, -4096):
            if any(ram[i:i + 4096]): break
            free += 4096
        print('memuse top used block', hex(0x02300000 + top), 'free below 129:', hex(free))
    elif k == 'heaps':                            # gRhDebug.heapMinFree (core, ITCM 0x01FF8000+)
        ram = bytes(h.emu.memory.read(0x01FF8000, 0x01FFFFFF, 1, False)); j = ram.find(bytes([0x42, 0x44, 0x48, 0x52]))
        print('heaps', j, [int.from_bytes(ram[j + 4 * (1 + 3 + i): j + 4 * (2 + 3 + i)], 'little') for i in range(12)] if j >= 0 else None)
    elif k.startswith('vram:'):                  # vram:NAME  display registers, palettes, BG VRAM -> caps/NAME.vram
        rd = lambda a, n: bytes(h.emu.memory.read(a, a + n, 1, False))[:n]
        blob = rd(0x04000000, 0x70) + rd(0x04001000, 0x70) + rd(0x05000000, 0x800) + rd(0x06000000, 0x80000) + rd(0x06200000, 0x20000)
        open('%s/%s.vram' % (OUT, k[5:]), 'wb').write(blob)
    elif k.startswith('waitobj:'):                # waitobj:X,Y  wait (up to 120 frames) until a shown sprite covers
        x, y = map(int, k[8:].split(','))          # screen pixel X,Y (Y 192+: bottom screen): blinking icons, any theme
        base = 0x07000000 if y < 192 else 0x07000400
        yy = y % 192
        sizes = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
                 (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}
        for _ in range(120):
            o = bytes(h.emu.memory.read(base, base + 0x3FF, 1, False))
            hit = False
            for i in range(128):
                a0, a1 = o[i * 8] | o[i * 8 + 1] << 8, o[i * 8 + 2] | o[i * 8 + 3] << 8
                if a0 & 0x300 == 0x200 or (a0 >> 14) == 3: continue
                w, hh = sizes[(a0 >> 14, a1 >> 14)]
                if a0 & 0x300 == 0x300: w, hh = w * 2, hh * 2      # (affine double size)
                sy, sx = a0 & 255, a1 & 511
                if sy >= 192: sy -= 256
                if sx >= 256: sx -= 512
                if sx <= x < sx + w and sy <= yy < sy + hh:
                    hit = True; break
            if hit: break
            h.run(1)
    elif k.startswith('swapfile:'):               # swapfile:FILE,TO,ADDR[,ADDR]  test setups: the loaders at ADDR (r1 = file of
        a_ = k[9:].split(','); fr_, to_ = int(a_[0]), int(a_[1])   # an archive) read file TO instead of FILE (a trainer card with stars)
        def sw_(ad_, s_):
            r_ = h.emu.memory.register_arm9
            if ad_ == 0x02003200 and os.environ.get('PALLOG'):
                sp_ = r_.r13; print('LoadNarc', r_.r1, r_.r2, 'heap', r_.r3, 'st', [h.emu.memory.unsigned.read_long(sp_ + 4 * q_) for q_ in range(4)], 'lr', hex(r_.r14))
            if ad_ == 0x02003200:             # (PaletteData_LoadNarc: r1 the archive, r2 the file; its register_exec
                if r_.r1 == 7 and r_.r2 == fr_:       # replaces an earlier swapfile's: all pairs in SW_)
                    r_.r2 = to_
                elif r_.r1 == 7 and r_.r2 in SW_:
                    r_.r2 = SW_[r_.r2]
                return 0
            if os.environ.get('SWLOG'): print('load', hex(ad_), hex(r_.r0), r_.r1)
            if r_.r1 == fr_ and (r_.r0 == 49 or r_.r0 > 0x02000000 or fr_ != 0) and not os.environ.get('SWLOG'):
                r_.r1 = to_
            return 0
        SW_ = globals().setdefault('SW_', {}); SW_[fr_] = to_
        for ad_ in a_[2:]:
            h.emu.memory.register_exec(int(ad_, 16) & ~1, sw_)
    elif k.startswith('tbat:'):                   # tbat:T1,T2  the next talk (LockAll) runs a battle against trainer T1 (and T2: a double
        t1_, t2_ = (int(v) for v in k[5:].split(',')); import struct as st_   # battle) instead of its script
        la_ = h.emu.memory.unsigned.read_long(0x020FAD00 + 96 * 4) & ~1; done_ = []
        def tb_(a_, s_):
            if not done_:
                done_.append(1); p_ = h.emu.memory.unsigned.read_long((h.emu.memory.register_arm9.r0 & 0xFFFFFFFF) + 8)
                for i_, b_ in enumerate(st_.pack('<HHHBBHH', 213, t1_, t2_, 0, 0, 97, 2)): h.emu.memory.write_byte(p_ + i_, b_)
                print('TBAT at', hex(p_), flush=True)
            return 0
        h.emu.memory.register_exec(la_, tb_)
    elif k.startswith('btype:'):                  # btype:HEX[,BALLS]  the next wild battle gets these battle type bits (20 Safari, 200 Pal Park,
        ty_ = k[6:].split(','); bt1_ = []          # 1000 Bug Contest), and that many Safari / Park / Sport Balls
        def bn_(a_, s_):
            if not bt1_:
                bt1_.append(1); h.emu.memory.register_arm9.r1 = int(ty_[0], 16); lr_ = h.emu.memory.register_arm9.r14 & ~1
                def br2_(a2_, s2_):
                    if len(bt1_) == 1:
                        bt1_.append(1); q_ = h.emu.memory.register_arm9.r0 & 0xFFFFFFFF; print('BTYPE', hex(q_), hex(h.emu.memory.unsigned.read_long(q_)), flush=True)
                        if len(ty_) > 1: h.emu.memory.write_long(q_ + int(ty_[2], 16), int(ty_[1]))
                    return 0
                h.emu.memory.register_exec(lr_, br2_)
            return 0
        h.emu.memory.register_exec(0x020518D8, bn_)
    elif k.startswith('scmd:'):                   # scmd:N[,HEX]  the next talk runs script command N (its arguments' bytes) instead of its script
        c_ = k[5:].split(','); import struct as st_
        la_ = h.emu.memory.unsigned.read_long(0x020FAD00 + 96 * 4) & ~1; dn_ = []
        def sc_(a_, s_):
            if not dn_:
                dn_.append(1); p_ = h.emu.memory.unsigned.read_long((h.emu.memory.register_arm9.r0 & 0xFFFFFFFF) + 8)
                for i_, b_ in enumerate(st_.pack('<H', int(c_[0])) + bytes.fromhex(c_[1] if len(c_) > 1 else '') + st_.pack('<HH', 97, 2)): h.emu.memory.write_byte(p_ + i_, b_)
            return 0
        h.emu.memory.register_exec(la_, sc_)
    elif k.startswith('args:'):                   # args:ADDR  every call of that function: r0-r7, lr, 6 stack words
        def ar_(a_, s_):
            r_ = h.emu.memory.register_arm9; sp_ = r_.r13 & 0xFFFFFFFF
            print('ARGS', hex(a_), [hex(getattr(r_, 'r%d' % q) & 0xFFFFFFFF) for q in range(8)], 'lr', hex(r_.r14 & 0xFFFFFFFF),
                  'st', [hex(h.emu.memory.unsigned.read_long(sp_ + 4 * q)) for q in range(12)], flush=True)
            return 0
        h.emu.memory.register_exec(int(k[5:], 16) & ~1, ar_)
    elif k == 'nopages':                          # test builds: the AMOLED theme without its screen pages
        PENDING_NOPAGES[0] = True; apply_nopages()
    elif k == 'wnull':                           # writes through a NULL pointer (address 0 / its mirror, the interrupt code): who
        wn_ = []
        def wnf_(a_, s_):
            r_ = h.emu.memory.register_arm9
            if len(wn_) < 12: wn_.append(1); print('NULLW', hex(a_), s_, 'pc', hex(r_.pc), 'lr', hex(r_.lr), 'sp', hex(r_.sp & 0xFFFFFFFF), [hex(getattr(r_, 'r%d' % q) & 0xFFFFFFFF) for q in range(13)],
                'stack', bytes(h.emu.memory.read(r_.sp & 0xFFFFFFFF, (r_.sp & 0xFFFFFFFF) + 192, 1, False)).hex(), flush=True)
            return 0
        for ad_ in (0x1b0, 0x44c, 0x470): h.emu.memory.register_write(ad_, wnf_, 4)
    elif k.startswith('objw:'):                  # objw:N  N frames: writes to entries 8 and 14 of every sprite colour row (upper screen): line, value, pc
        ow_ = []; ofr_ = [0]
        def ow_f(a_, s_):
            ow_.append((ofr_[0], h.emu.memory.unsigned.read_short(0x04000006), (a_ - 0x05000200) >> 5, (a_ >> 1) & 15, a_, h.emu.memory.register_arm9.pc)); return 0
        wat_ = [0x05000200 + r_ * 32 + 2 * e_ for r_ in range(16) for e_ in (8, 14)]
        def oa_f(a_, s_):
            ow_.append((ofr_[0], h.emu.memory.unsigned.read_short(0x04000006), 'O%d' % ((a_ >> 3) & 127), hex(h.emu.memory.unsigned.read_short(a_ & ~7)), a_, h.emu.memory.register_arm9.lr)); return 0
        for q_ in (0, 1, 4, 5, 22, 23): h.emu.memory.register_write(0x07000000 + q_ * 8, oa_f, 6)
        for ad_ in wat_: h.emu.memory.register_write(ad_, ow_f, 2)
        for fi in range(int(k[5:])):
            ofr_[0] = fi; n0_ = len(ow_); h.run(1)
            v_ = [h.emu.memory.unsigned.read_short(0x05000200 + r_ * 32 + 28) for r_ in range(16)]
            v8_ = [h.emu.memory.unsigned.read_short(0x05000200 + r_ * 32 + 16) for r_ in range(16)]
            ov_ = []
            for q_ in range(128):
                o_ = [h.emu.memory.unsigned.read_short(0x07000000 + q_ * 8 + 2 * z_) for z_ in range(3)]
                if (o_[0] & 0x300) != 0x200 and (o_[0] & 255) != 192 and o_[1] >> 14 == 3: ov_.append((q_, hex(o_[2] & 1023), o_[2] >> 12))
            print('OBJW', fi, [(l_, r_, e_, hex(p_)) for (_f, l_, r_, e_, a_, p_) in ow_[n0_:] if r_ in (0, 1, 14, 15) or type(r_) is str][:60], '14:', [hex(x_) for x_ in v_], '8:', [hex(x_) for x_ in v8_], 'spr', ov_)
        for ad_ in wat_: h.emu.memory.register_write(ad_, None, 2)
    elif k.startswith('reccol:'):                # reccol:N  the VS Recorder's colour (0-4): written wherever the recorder looks it up
        rc_ = int(k[7:])
        def recf_(a_, s_):
            h.emu.memory.unsigned[h.emu.memory.register_arm9.r0 + 0x5c] = rc_
            return 0
        for ad_ in (0x222dac0, 0x222daf0): h.emu.memory.register_exec(ad_, recf_)
    elif k.startswith('poke:'):                   # poke:ADDR,HEXBYTES  write bytes into memory (test setups)
        a, _, hx = k[5:].partition(',')
        for i, v in enumerate(bytes.fromhex(hx)):
            h.emu.memory.write_byte(int(a, 16) + i, v)
    elif k.startswith('foehp:'):                 # foehp:SPECIES,LEVEL,HP  the battle record of that wild Pokemon (species
        # u16 at +0, level +0x34, current HP +0x4C, max HP +0x50; the heap decides where): its current HP set
        sp, lv, hpv = [int(v) for v in k[6:].split(',')]
        ram = bytes(h.emu.memory.read(0x02000000, 0x023FFFFF, 1, False)); n = 0
        for o in range(0, len(ram) - 0x60, 4):
            if ram[o] == sp & 255 and ram[o + 1] == sp >> 8 and ram[o + 0x34] == lv and 0 < ram[o + 0x50] | ram[o + 0x51] << 8 < 1000                     and ram[o + 0x4C:o + 0x4E] == ram[o + 0x50:o + 0x52]:
                h.emu.memory.write_byte(0x02000000 + o + 0x4C, hpv & 255); h.emu.memory.write_byte(0x02000000 + o + 0x4D, hpv >> 8); n += 1
        print('foehp set', n)
    elif k.startswith('peek:'):                  # peek:ADDR[,COUNT]  print COUNT bytes (hex) at ADDR
        a, _, c = k[5:].partition(',')
        print('peek', k[5:], bytes(h.emu.memory.read(int(a, 16), int(a, 16) + int(c or '4') - 1, 1, False)).hex())
    elif k.startswith('ramdump:'):              # ramdump:NAME  main RAM (4 MB) -> caps/NAME.ram
        open('%s/%s.ram' % (OUT, k[8:]), 'wb').write(bytes(h.emu.memory.read(0x02000000, 0x023FFFFF, 1, False))[:0x400000])
    elif k == 'pc':                               # arm9 registers, a few frames apart (hangs)
        for _ in range(6):
            r = h.emu.memory.register_arm9
            print('pc', hex(r.pc), 'lr', hex(r.lr), 'sp', hex(r.sp), [hex(getattr(r, 'r%d' % q)) for q in range(8)])
            h.run(7)
    elif k.startswith('blob:'):                  # blob:OFF[,OFF...]  words of the theme's loaded code (offsets from RHTB_BASE)
        ram = bytes(h.emu.memory.read(0x02000000, 0x023FFFFF, 1, False)); bb = ram.find(b'RHTB')
        while bb >= 0 and not (bb < int.from_bytes(ram[bb + 4:bb + 8], 'little') - 0x02000000 < bb + 0x10000):
            bb = ram.find(b'RHTB', bb + 1)
        print('blob', hex(0x02000000 + bb), [(o, hex(int.from_bytes(ram[bb + int(o, 16):bb + int(o, 16) + 4], 'little'))) for o in k[5:].split(',')])
    elif k.startswith('sigs:'):                   # sigs:N  N frames: the screen fingerprint and the page shown, per frame
        j = sig_addr()
        out_ = []
        for _ in range(int(k[5:])):
            h.run(1)
            out_.append('%08x/%08x' % (h.emu.memory.unsigned.read_long(j + 4), h.emu.memory.unsigned.read_long(j + 8)) if j else '-')
        print('sigs', ' '.join(out_))
    elif k.startswith('pcs:'):                    # pcs:N  N frames: where the CPU is at each frame's end (histogram)
        import collections as _c
        hist = _c.Counter()
        for _ in range(int(k[4:])):
            h.run(1)
            hist[h.emu.memory.register_arm9.pc >> 6 << 6] += 1
        print('pcs', ' '.join('%x:%d' % kv for kv in hist.most_common(25)))
    elif k.startswith('trail:'):                  # trail:ADDR,SIZE[,N]  logs the last N (400) instructions run in the range; 'trailp' prints them
        import collections as _c2
        q_ = k[6:].split(','); trail_ = _c2.deque(maxlen=int(q_[2]) if len(q_) > 2 else 400)
        def tl_(ad_, s_):
            r_ = h.emu.memory.register_arm9
            trail_.append((ad_ & 0xFFFFFFFF, r_.sp & 0xFFFFFFFF, r_.r0 & 0xFFFFFFFF, r_.r1 & 0xFFFFFFFF, r_.r2 & 0xFFFFFFFF, r_.r3 & 0xFFFFFFFF, r_.r4 & 0xFFFFFFFF, r_.r5 & 0xFFFFFFFF)); return 0
        h.emu.memory.register_exec(int(q_[0], 16), tl_, int(q_[1], 16))
    elif k == 'trailp':
        for t_ in trail_: print('sym trail', ' '.join('%x' % v_ for v_ in t_))
    elif k.startswith('heaps:'):                 # heaps:3,25  free bytes (total, largest block) of the game's heaps with these (hex) ids
        rl_ = h.emu.memory.unsigned.read_long; rb_ = h.emu.memory.unsigned.read_byte
        inf_ = rl_(0x0201A9C0) & 0xFFFFFFFF; hs_ = rl_(inf_) & 0xFFFFFFFF; ix_ = rl_(inf_ + 0x10) & 0xFFFFFFFF
        for id_ in k[6:].split(','):
            hd_ = rl_(hs_ + 4 * rb_(ix_ + int(id_, 16))) & 0xFFFFFFFF; L_ = []; p_ = 0
            if 0x02000000 <= hd_ < 0x02400000:
                p_ = rl_(hd_ + 0x24) & 0xFFFFFFFF
                while 0x02000000 <= p_ < 0x02400000 and len(L_) < 500: L_.append(rl_(p_ + 4)); p_ = rl_(p_ + 12) & 0xFFFFFFFF
            print('sym heap', id_, hex(hd_), 'free', sum(L_), 'largest', max(L_ or [0]), 'blocks', len(L_))
    elif k == 'regs':                             # regs  the ARM9's registers and the return addresses on its stack
        r_ = h.emu.memory.register_arm9; rl_ = h.emu.memory.unsigned.read_long; sp_ = r_.sp & 0xFFFFFFFF
        print('sym regs pc %x lr %x sp %x' % (r_.pc & 0xFFFFFFFF, r_.lr & 0xFFFFFFFF, sp_), [hex(getattr(r_, 'r%d' % q_) & 0xFFFFFFFF) for q_ in range(12)])
        print('sym stack', ' '.join('%x' % v_ for v_ in (rl_(sp_ + 4 * q_) for q_ in range(120)) if 0x01FF8000 <= v_ < 0x023E0000))
    elif k.startswith('dbg:'):                    # dbg:N  test builds: switch parts of the AMOLED theme off (gRhScreenSig.dbg)
        PENDING_DBG[0] = int(k[4:]); apply_nopages()
    elif k.startswith('times:'):                  # times:N  N frames: scanlines the theme's parts took (test builds): ThemeTask,
        j = sig_addr()                            # RegTask, ThemeOam, ThemeRead, ThemePltt - summed over the N frames
        t0 = [h.emu.memory.unsigned.read_long(j + 36 + 4 * q) for q in range(16)] if j else [0] * 16
        h.run(int(k[6:]))
        j = sig_addr()
        t1 = [h.emu.memory.unsigned.read_long(j + 36 + 4 * q) for q in range(16)] if j else [0] * 16
        print('times', ' '.join(str(b - a) for a, b in zip(t0, t1)))
    elif k.startswith('calls:'):                  # calls:N  N frames: sprite copies per frame (count, bytes) - test builds
        j = sig_addr(); out_ = []
        for _ in range(int(k[6:])):
            h.run(1)
            v_ = h.emu.memory.unsigned.read_long(j + 24) if j else 0
            out_.append('%d/%d' % (v_ & 4095, v_ >> 12))
        print('calls', ' '.join(out_))
    elif k == 'pos':                              # the player's map and tile (lag test: the same walk, fewer tiles)
        print('pos', play.player(m))
    elif k == 'heap0':                            # gRhHeap0 (src/rh_theme.c, test builds): heap 0 free, lowest seen
        ram = bytes(h.emu.memory.read(0x023D8000, 0x023DFFFF, 1, False)); j = ram.find(b'RHH0'); got = None
        while j >= 0:                             # (the struct: two sizes follow; the code's literal: addresses)
            v = [int.from_bytes(ram[j + 4 * i:j + 4 * i + 4], 'little') for i in (1, 2)]
            if all(v_ < 0x400000 for v_ in v): got = v; break
            j = ram.find(b'RHH0', j + 1)
        print('heap0', got)
    elif k.startswith('regs:'):                   # regs:N  N frames: the sub engine's blend registers as written
        for _ in range(int(k[5:])):
            r = io_regs()
            apply_nopages()
            print('regs', ' '.join('%04x' % int.from_bytes(r[0x70 + o:0x72 + o], 'little') for o in (0x0, 0x48, 0x4A, 0x50, 0x52, 0x54, 0x6C, -0x70 + 0x6C)))
            h.run(1)
    elif k.startswith('oamd:'):                   # oamd:N:X0,Y0,X1,Y1  N frames: the main engine's sprites touching the box (slot, attributes)
        _, n_, box_ = k.split(':'); X0, Y0, X1, Y1 = map(int, box_.split(','))
        SZ = [[(8,8),(16,16),(32,32),(64,64)], [(16,8),(32,8),(32,16),(64,32)], [(8,16),(8,32),(16,32),(32,64)]]
        for f_ in range(int(n_)):
            h.run(1); b_ = bytes(h.emu.memory.read(0x07000000, 0x07000400, 1, False)); r_ = []
            for i_ in range(128):
                a0, a1, a2 = (b_[i_ * 8 + j] | b_[i_ * 8 + j + 1] << 8 for j in (0, 2, 4))
                if a0 >> 8 & 3 == 2 or a0 >> 14 == 3: continue
                w_, h_ = SZ[a0 >> 14][a1 >> 14]; x_, y_ = a1 & 511, a0 & 255
                x_ -= 512 * (x_ >= 256); y_ -= 256 * (y_ >= 192)
                if x_ < X1 and x_ + w_ > X0 and y_ < Y1 and y_ + h_ > Y0: r_.append('%d:%d,%d %dx%d t%x p%d r%d m%d' % (i_, x_, y_, w_, h_, a2 & 1023, a2 >> 12, a2 >> 10 & 3, a0 >> 10 & 3))
            print('OAMD', f_, ' | '.join(r_))
    elif k.startswith('oam:'):                    # oam:N  N frames: main OAM entries using the top 16 KB of OBJ VRAM (overlays)
        for _ in range(int(k[4:])):
            o = bytes(h.emu.memory.read(0x07000000, 0x070003FF, 1, False))
            sh = 5 + (h.emu.memory.unsigned.read_long(0x04000000) >> 20 & 3)
            ent = []
            for q in range(128):
                a0, a1, a2 = (int.from_bytes(o[q * 8 + 2 * w:q * 8 + 2 * w + 2], 'little') for w in range(3))
                if (a0 & 0x300) != 0x200 and ((a2 & 1023) << sh) >= 0x10000 - 8 * 0x800 and a1 >> 14 == 3:
                    ent.append((q, a0 & 255, a1 & 511, a2 >> 12))
            boxes = []
            for q in range(128):
                a0, a1, a2 = (int.from_bytes(o[q * 8 + 2 * w:q * 8 + 2 * w + 2], 'little') for w in range(3))
                if (a0 & 0x300) != 0x200 and a0 >> 14 == 0 and a1 >> 14 == 3 and ((a2 & 1023) << sh) < 0x10000 - 8 * 0x800:
                    boxes.append((q, a0 & 255, a1 & 511))
            print('oam ovl', ent, 'boxes', boxes)
            h.run(1)
    elif k.startswith('vc:'):                    # vc:N  N frames: VCOUNT where ThemeTask ran / a page change began / ended (VPROBE)
        for fi in range(int(k[3:])):
            h.run(1); j = sig_addr(); r = h.emu.memory.unsigned.read_long
            t = [r(j + 4 * (9 + q)) for q in (9, 10, 11, 12, 13)] if j else [0] * 5
            print('vc', fi, ' '.join('%d@%d' % (x & 0xFFFF, x >> 16) for x in t), ('%08x heap %x' % (r(j + 4), r(j + 12))) if j else '-')
    elif k.startswith('rd:'):                     # rd:N:ADDR[,ADDR]  N frames: 16-bit reads (registers)
        _, nf, ads = k.split(':')
        for fi in range(int(nf)):
            h.run(1); print('rd', fi, ' '.join('%04x' % h.emu.memory.unsigned.read_short(int(a_, 16)) for a_ in ads.split(',')))
    elif k.startswith('ltrace:'):                 # ltrace:NAME=ADDR,..  the scanline each address is reached at (one line a frame)
        lt_ = {}
        def lh_(a2_, s2_, tab_=lt_): h.emu.memory.unsigned.read_short(0x04000006); EV_.append('%s:%d' % (tab_[a2_], h.emu.memory.unsigned.read_short(0x04000006))); return 0
        EV_ = globals().setdefault('EV_', [])
        for it_ in k[7:].split(','):
            nm_, ad_ = it_.split('='); lt_[int(ad_, 16)] = nm_; h.emu.memory.register_exec(int(ad_, 16), lh_)
    elif k == 'lt':
        print('lt', ' '.join(globals().get('EV_', []))); globals().get('EV_', []).clear()
    elif k == 'oamstat':                          # sprite copies by loader and size (one frame pair)
        import collections as co_
        OS_ = globals().setdefault('OS_', co_.Counter())
        def os_(a2_, s2_):
            r_ = h.emu.memory.register_arm9; OS_['%08x sz%d' % (a2_, r_.r2)] += 1; return 0
        for q_ in (0x020CFDC8, 0x020B78C4, 0x020CFE1C, 0x020B78B0): h.emu.memory.register_exec(q_, os_)
        OS_.clear(); h.run(4); print('oamstat 4 frames', sorted(OS_.items()))
        for q_ in (0x020CFDC8, 0x020B78C4, 0x020CFE1C, 0x020B78B0): h.emu.memory.register_exec(q_, None)
    elif k == 'bldw':                             # who writes the sub screen's BLDCNT
        def bw_(a2_, s2_):
            r_ = h.emu.memory.register_arm9; EV2_.append('w%x pc %08x lr %08x v %04x line %d' % (s2_, r_.pc, r_.lr, h.emu.memory.unsigned.read_short(0x04001050), h.emu.memory.unsigned.read_short(0x04000006))); return 0
        EV2_ = globals().setdefault('EV2_', [])
        h.emu.memory.register_write(0x04001050, bw_, 4)
    elif k.startswith('ptr:'):                    # ptr:N:IDX,..  N frames: page, fingerprint, blend, probes, palette RAM
        _, nf, ix_ = k.split(':'); mu_ = h.emu.memory.unsigned
        sg_ = next((a for a in range(0x02000000, 0x02400000, 4) if m[a] == 0x53 and m[a+1] == 0x48 and m[a+2] == 0x53 and m[a+3] == 0x47), None) if False else None
        import struct as st_
        if sg_ is None:
            blob_ = bytes(m[0x02000000:0x02400000]); sg_ = 0x02000000 + blob_.find(b'RHSG')
        for fi in range(int(nf)):
            h.run(1)
            if b'RHSG' not in blob_: print('f%d' % fi)
            else: print('f%d sig %d shown %d bl %04x mb %x t9-15 %s | %s' % (fi, m.read_long(sg_ + 4), m.read_long(sg_ + 8), mu_.read_short(0x04001050), mu_.read_short(0x0400106C), ' '.join('%x' % m.read_long(sg_ + 36 + 4 * t_) for t_ in range(9, 16)),
                  ' '.join('%04x' % mu_.read_short(0x05000000 + 2 * int(i_)) for i_ in ix_.split(','))))
            for e_ in globals().get('EV2_', []): print('     ', e_)
            globals().get('EV2_', []).clear()
    elif k == 'ovdump':                           # the overlay entries: their state, slot, VRAM words (needs syms.txt)
        sy_ = dict((l.split()[2], int(l.split()[0], 16)) for l in open(SP + '/syms.txt') if len(l.split()) == 3)
        bb_ = sig_addr() - sy_['gRhScreenSig']; m = h.emu.memory.unsigned
        p_, n_ = m.read_long(sy_['sObjCopies'] + bb_), m.read_long(sy_['sObjCopyCount'] + bb_)
        print('ovdump', hex(p_), n_)
        for q_ in range(n_):
            w0_, w1_, mi_ = [m.read_long(p_ + 12 * q_ + 4 * r2_) for r2_ in range(3)]
            if w0_ >> 14 & 1 or (w0_ >> 15 & 1 and (mi_ != 1 or m.read_long(0x06600000 + (w0_ >> 16) * 4) != w1_)):
                print('  %d %08x %08x mine %x' % (q_, w0_, w1_, mi_), 'tile %d x %d y %d' % (w1_ >> 9 & 1023, w1_ & 511, w0_ >> 16 & 255) if w0_ >> 14 & 1 else 'word %08x' % m.read_long(0x06600000 + (w0_ >> 16) * 4),
                      ' '.join('%04x' % h.emu.memory.unsigned.read_short(0x07000400 + (mi_ - 2) * 8 + 2 * t_) for t_ in range(3)) if w0_ >> 14 & 1 and 2 <= mi_ < 200 else '')
    elif k.startswith('btrace:'):                 # btrace:NAME,..  the blob's functions: the lines they start and return at (ptr: prints them)
        sb_ = {l_.split()[2]: int(l_.split()[0], 16) for l_ in open(SP + '/syms.txt') if len(l_.split()) == 3}
        bb2_ = sig_addr() - sb_['gRhScreenSig']; EV2_ = globals().setdefault('EV2_', []); BT_ = {}; BR_ = set()
        def br_(a2_, s2_): EV2_.append('    %3d ret %x' % (h.emu.memory.unsigned.read_short(0x04000006), a2_)); return 0
        def bt_(a2_, s2_):
            r_ = h.emu.memory.register_arm9; EV2_.append('%3d %s <- %x  %s' % (h.emu.memory.unsigned.read_short(0x04000006), BT_.get(a2_, '?'), r_.lr, 'r1 %x r2 %x ' % (r_.r1, r_.r2) + ' '.join('%s=%d' % (v_[1:], h.emu.memory.unsigned.read_long(bb2_ + sb_[v_])) for v_ in ('sFrame', 'sBgFrame', 'sBgLoop', 'sPalEarly', 'sPalCommit', 'sOldCount') if v_ in sb_)))
            q_ = r_.lr & ~1
            if q_ not in BR_: BR_.add(q_); h.emu.memory.register_exec(q_, br_)
            return 0
        for n_ in k[7:].split(','):
            ad_ = int(n_.split('=')[1], 16) if '=' in n_ else bb2_ + (sb_[n_] & ~1); BT_[ad_] = n_; h.emu.memory.register_exec(ad_, bt_)
    elif k.startswith('vwr:'):                    # vwr:ADDR[,ADDR]  who writes those VRAM addresses (4 bytes each), at which line
        def vw_(a2_, s2_):
            r_ = h.emu.memory.register_arm9
            EV2_.append('vram %x size %d pc %08x lr %08x line %d' % (a2_, s2_, r_.pc, r_.lr, h.emu.memory.unsigned.read_short(0x04000006)))
        EV2_ = globals().setdefault('EV2_', [])
        for ad_ in k[4:].split(','): h.emu.memory.register_write(int(ad_, 16), vw_, 4)
    elif k == 'hpt':                              # the HP text overlays' state (src/battle/rh_hptext.c) at every main sprite copy
        def hp_(a2_, s2_):
            r_ = h.emu.memory.register_arm9; u_ = h.emu.memory.unsigned; y_ = u_.read_long(0x023C4020)
            B_ = lambda o_, n_: ' '.join('%3d' % m[y_ + o_ + q_] for q_ in range(n_))
            EV2_.append('%3d off %3x put %s box %s mov %s tile %s sync %s' % (u_.read_short(0x04000006), r_.r1, B_(-16, 8), B_(-8, 8), ' '.join('%x' % u_.read_short(y_ + 0x14 + 2 * q_) for q_ in range(8)),
                        ' '.join('%x' % u_.read_short(y_ - 0x50 + 8 * q_) for q_ in range(8)), ' '.join('%08x' % u_.read_long(y_ + 4 * q_) for q_ in range(4))))
        EV2_ = globals().setdefault('EV2_', [])
        h.emu.memory.register_exec(0x023DC8A8, hp_)
    elif k == 'mapw':                             # map copies (RH_BgCopyMap's place): layer, size, one value or not
        def mw_(a2_, s2_):
            r_ = h.emu.memory.register_arm9; u_ = h.emu.memory.unsigned
            v_ = {u_.read_short(r_.r1 + 2 * q_) for q_ in range(0, r_.r3 // 2, 7)}
            EV2_.append('map bg%d off %x size %x values %d line %d lr %08x' % (r_.r0, r_.r2, r_.r3, len(v_), u_.read_short(0x04000006), r_.lr)); return 0
        EV2_ = globals().setdefault('EV2_', [])
        h.emu.memory.register_exec(0x0201C014, mw_)
    elif k.startswith('palw:'):                   # palw:IDX  who writes that palette RAM entry
        def pw_(a2_, s2_):
            r_ = h.emu.memory.register_arm9; j_ = sig_addr() or 0
            EV2_.append('pal %x size %d pc %08x (blob %x) lr %08x (blob %x) v %04x line %d' % (a2_, s2_, r_.pc, r_.r15 - j_ + PWS_, r_.lr, r_.r14 - j_ + PWS_, h.emu.memory.unsigned.read_short(a2_), h.emu.memory.unsigned.read_short(0x04000006))); return 0
        EV2_ = globals().setdefault('EV2_', [])
        PWS_ = {l_.split()[2]: int(l_.split()[0], 16) for l_ in open(SP + '/syms.txt')}['gRhScreenSig']
        h.emu.memory.register_write(0x05000000 + 2 * int(k[5:]) if len(k) < 11 else int(k[5:], 16), pw_, 2)
    elif k == 'qtrace':                           # who runs the game's task queues, when (0x0201F880: r0 = the queue)
        def qt_(a2_, s2_):
            r_ = h.emu.memory.register_arm9; print('  queue %08x lr %08x line %d' % (r_.r0, r_.lr, h.emu.memory.unsigned.read_short(0x04000006))); return 0
        h.emu.memory.register_exec(0x0201F880, qt_)
        print('sys', ['%08x' % h.emu.memory.unsigned.read_long(0x021D110C + 4 * q_) for q_ in range(12)])
    elif k.startswith('sym:'):                    # sym:NAME,NAME  the theme blob's variables (syms.txt: nm of build/rhtheme_linked.o)
        tab_ = {l_.split()[2]: int(l_.split()[0], 16) for l_ in open(SP + '/syms.txt')}
        j = sig_addr()
        if j: print('sym', ' '.join('%s=%x' % (n_, h.emu.memory.unsigned.read_long(j + tab_[n_] - tab_['gRhScreenSig'])) for n_ in k[4:].split(',')))
    elif k.startswith('queue:'):                  # queue:ADDR  the tasks of a game task queue (function, priority)
        q_ = int(k[6:], 16); rl_ = h.emu.memory.unsigned.read_long; print('queue head', ' '.join('%08x' % rl_(q_ + 4 * n_) for n_ in range(16)))
    elif k == 'probe':                            # the theme's probes (gRhScreenSig: raw, shown, calls, t[0..15])
        j = sig_addr(); rl_ = h.emu.memory.unsigned.read_long
        if j: print('probe %08x %08x calls %x t' % (rl_(j + 4), rl_(j + 8), rl_(j + 24)), ' '.join('%d:%x' % (q_, rl_(j + 36 + 4 * q_)) for q_ in range(16)),
                    'pal', '%04x' % h.emu.memory.unsigned.read_short(0x05000000 + 2 * 743), 'bld %04x' % h.emu.memory.unsigned.read_short(0x04001050))
    elif k == 'sigdbg':
        j = sig_addr()
        print('sigdbg', [h.emu.memory.unsigned.read_long(j + 4 * i) for i in range(1, 5)] if j else None)
    elif k == 'amdbg':
        for a in range(0x023D8000, 0x02400000, 4):
            if m[a] == 0x52 and m[a+1] == 0x48 and m[a+2] == 0x41 and m[a+3] == 0x44:
                print('amdbg', [m.read_long(a + 4 * i) for i in range(1, 6)]); break
    elif k[0] == 'W':
        h.run(int(k[1:]))
    elif k[0] == 'T':
        x, y = k[1:].split(',')
        h.command(['touch', x, y, '10']); h.run(20)
    else:
        h.hold(k[0], int(k[1:]) if len(k) > 1 else 4); h.run(8)
print('end', mode, play.player(m))
