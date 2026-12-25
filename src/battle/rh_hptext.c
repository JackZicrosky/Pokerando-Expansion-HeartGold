// romhack: AMOLED theme, battle HP boxes. The owner's design gives the box text (name, gender, level, HP numbers)
// white with a grey shadow, and the box art itself other colours in the same palette entries (text 14 = the frame's
// dark grey, shadow 2 = the body's near-black): 18 colours, more than the box's one 16-colour palette row holds.
// So every frame, right after the game copied its sprites to the hardware (the theme's task, vwait queue), each HP-box
// sprite gets an overlay sprite in front of it: a copy of only its text pixels, with a palette row of its own (text
// white, shadow grey). Text pixels = the ones in entries 14/2 where the box art has neither (whatever the game drew:
// any name, gender, level, number), plus the art's own text (the "/" between the HP numbers).
// Called by the theme (src/rh_theme.c, AMOLED only) through the entry at the start of this overlay.
#include "../../include/types.h"

#define FS_InitFile   ((void (*)(void *))0x020D7F98)                 // ARM
#define FS_OpenFile   ((BOOL (*)(void *, const char *))0x020D8278)   // ARM
#define FS_CloseFile  ((BOOL (*)(void *))0x020D82C0)                 // ARM
#define FS_ReadFile   ((s32 (*)(void *, void *, s32))0x020D83CC)     // ARM
#define FS_SeekFile   ((BOOL (*)(void *, s32, u32))0x020D83DC)       // ARM
#define FSFILE_SIZE   0x48

#define OAM       ((vu16 *)0x07000000)
#define OBJ_PAL   ((vu16 *)0x05000200)
#define OBJ_VRAM  0x06400000
#define OBJ_TOP   0x10000                 // main OBJ VRAM in battle: bank E, 64 KB
#define MAX_PIECES 8                      // HP-box sprites (64x64): 2 per box, up to 4 boxes (double battles)
#define MAX_ART    8
#define TEXT_COLOUR   0x7FFF              // owner: white text
#define SHADOW_COLOUR 0x2D6B              // owner: (11,11,11) shadow
#define NO_ART     0xFF

// the box art's masks (data/rh_hpart.bin, made by tools/rh/gen_rh_amoled.py from the narc 8 gauge sprites): per sprite
// half, 1 = an art pixel of entry 14/2 that is not text. The halves in use are kept for the rest of the battle.
static struct { u32 key; u8 mask[512]; } sArt[MAX_ART];
static u32 sArtN;
static struct { u32 sum; u16 tile; u8 art; } sPiece[MAX_PIECES];

// A 64x64 sprite's tile row (8 pixels, one word of its graphics) and the masks' byte for the same 8 pixels: tile t,
// row r is word t * 8 + r and mask byte (t / 8 * 8 + r) * 8 + t % 8. Bit q: pixel q of the row (low nibble first).
#define MASK_BYTE(t, r) ((((t) >> 3) * 8 + (r)) * 8 + ((t) & 7))

// the row's pixels in entry 14 or 2 (1110 / 0010: bit 1 set, bit 0 clear, bits 2 and 3 equal), one bit each
static u32 Bits14or2(u32 w)
{
    u32 c = (w >> 1) & ~w & ~((w >> 2) ^ (w >> 3)) & 0x11111111;
    c = (c | c >> 3) & 0x03030303;
    c = (c | c >> 6) & 0x000F000F;
    return (c | c >> 12) & 0xFF;
}

// back: 8 bits -> their pixels' nibbles all set
static u32 Nibbles(u32 b)
{
    b = (b | b << 12) & 0x000F000F;
    b = (b | b << 6) & 0x03030303;
    return ((b | b << 3) & 0x11111111) * 15;
}

static u32 Count8(u32 x)
{
    x = x - ((x >> 1) & 0x55);
    x = (x & 0x33) + ((x >> 2) & 0x33);
    return (x + (x >> 4)) & 0x0F;
}

// how well a half's mask fits a box sprite: its art pixels shown in 14/2 (the theme's tile patches may have moved a
// few to spare entries). A row at a time: this runs in the vertical blank when the boxes appear
static s32 Score(const u8 *mask, const u8 *chr)
{
    const u32 *w = (const u32 *)chr;
    s32 s = 0;
    u32 t, r;
    for (t = 0; t < 64; t++)
        for (r = 0; r < 8; r++)
        {
            u32 m = mask[MASK_BYTE(t, r)];
            if (m != 0)
                s += 2 * (s32)Count8(m & Bits14or2(w[t * 8 + r])) - (s32)Count8(m);
        }
    return s;
}

// the art of the box sprites without one: every half's mask scored against them, the best kept
static void MatchArt(const u8 *const *chr, u32 n)
{
    static u8 sMask[512];
    u32 file[FSFILE_SIZE / 4], hdr[2], i, k, a, bestKey[MAX_PIECES], bestAt[MAX_PIECES];
    s32 best[MAX_PIECES];
    for (k = 0; k < n; k++)
    {
        best[k] = 0;
        bestKey[k] = 0;
    }
    FS_InitFile(file);
    if (!FS_OpenFile(file, "data/rh_hpart.bin"))
        return;
    // every half scored; then only the winners' masks read again (by position: 8 + index * 516)
    if (FS_ReadFile(file, hdr, 8) == 8 && hdr[0] == 0x50484852)
        for (i = 0; i < hdr[1]; i++)
        {
            u32 key;
            if (FS_ReadFile(file, &key, 4) != 4 || FS_ReadFile(file, sMask, 512) != 512)
                break;
            for (k = 0; k < n; k++)
            {
                s32 sc;
                if (sPiece[k].art == NO_ART && (sc = Score(sMask, chr[k])) > best[k])
                {
                    best[k] = sc;
                    bestKey[k] = key;
                    bestAt[k] = 8 + i * 516 + 4;
                }
            }
        }
    for (k = 0; k < n; k++)
    {
        if (sPiece[k].art != NO_ART || best[k] <= 0)
            continue;
        for (a = 0; a < sArtN && sArt[a].key != bestKey[k]; a++)
            ;
        if (a == sArtN)
        {
            if (sArtN == MAX_ART)
                continue;
            FS_SeekFile(file, bestAt[k], 0);
            if (FS_ReadFile(file, sArt[a].mask, 512) != 512)
                continue;
            sArt[a].key = bestKey[k];
            sArtN++;
        }
        sPiece[k].art = (u8)a;
    }
    FS_CloseFile(file);
}

u32 LONG_CALL GetBuf(u32 idx, BOOL faded);    // src/rh_theme.c (always loaded: called through a register)

// (the game's unfaded colours: the boxes are still found while the screen fades, e.g. leaving the battle)
static BOOL IsHpRow(u32 r)
{
    return (GetBuf(256 + r * 16 + 5, FALSE) & 0x7FFF) == 0x0240 && (GetBuf(256 + r * 16 + 6, FALSE) & 0x7FFF) == 0x1303
        && (GetBuf(256 + r * 16 + 8, FALSE) & 0x7FFF) == 0x02DF;
}

// the overlays' colour c faded as far as the box art is (the game fades the palettes: to black when the battle ends,
// toward light blue at a level-up; the overlays' own row is not one it fades). Any fade is u + (target - u) * k / 16 on
// every entry: what is left of a colour is the distance between two of the box row's entries, 8 (yellow, red 31) and 2
// (dark), now against unfaded - and entry 2 itself says how much of the target came in
static u32 Faded(u32 c, u32 boxRow)
{
    u32 u8_ = GetBuf(256 + boxRow * 16 + 8, FALSE) & 0x7FFF, c8 = OBJ_PAL[boxRow * 16 + 8] & 0x7FFF;
    u32 u2 = GetBuf(256 + boxRow * 16 + 2, FALSE) & 0x7FFF, c2 = OBJ_PAL[boxRow * 16 + 2] & 0x7FFF;
    s32 full = (s32)(u8_ & 31) - (s32)(u2 & 31), left = (s32)(c8 & 31) - (s32)(c2 & 31), v;
    u32 out = 0, sh;
    if ((c8 == u8_ && c2 == u2) || full <= 0)
        return c;
    if (left < 0)
        left = 0;
    left = left * 16 / full;
    for (sh = 0; sh < 15; sh += 5)
    {
        v = (s32)(c2 >> sh & 31) + ((s32)(c >> sh & 31) - (s32)(u2 >> sh & 31)) * left / 16;
        out |= (u32)(v < 0 ? 0 : v > 31 ? 31 : v) << sh;
    }
    return out;
}

static BOOL Free(u32 j)
{
    return (OAM[j * 4] & 0x300) == 0x200 || (OAM[j * 4] & 255) == 192;
}

#define OVL_SLOT(k) ((OBJ_TOP - ((k) + 1) * 0x800) >> shift)    // the overlay of box sprite k: its first tile

// the shown HP-box sprites (not the overlays): their OAM indices and graphics; the palette rows shown sprites use,
// and whether any sprite has graphics where the overlays go
static u32 Boxes(u32 shift, u16 *idx, const u8 **chr, u32 *used)
{
    u32 i, n = 0, high = 0;
    *used = 0;
    for (i = 0; i < 128; i++)
    {
        u32 a0 = OAM[i * 4], a1 = OAM[i * 4 + 1], a2 = OAM[i * 4 + 2];
        if ((a0 & 0x300) == 0x200)
            continue;
        if ((a2 & 1023) >= OVL_SLOT(MAX_PIECES - 1) && (a2 & 1023) <= OVL_SLOT(0) && (a0 & 255) != 192)
            continue;                                         // (an overlay already in)
        *used |= 1 << (a2 >> 12);
        if ((a2 & 1023) << shift > high)
            high = (a2 & 1023) << shift;
        if ((a0 & 0x100) || (a0 & 0x2000) || a0 >> 14 != 0 || a1 >> 14 != 3 || !IsHpRow(a2 >> 12) || n >= MAX_PIECES)
            continue;
        idx[n] = i;
        chr[n] = (const u8 *)(OBJ_VRAM + ((a2 & 1023) << shift));
        n++;
    }
    return high >= OBJ_TOP - MAX_PIECES * 0x800 ? 0 : n;      // (sprites where the overlays would go: none)
}

static u32 sRow;
// (a box that flashes by itself, at a level-up, does it in another palette row: its text in a second row then, 0: none)
static u32 sRow2, sBoxRow, sBoxRow2;
static u8 sPut[MAX_PIECES];          // 1 + the OAM index of each box sprite's overlay (0: none)
// (the OAM entries whose copy concerns RH_HpSync, a bit each: the overlays' and their box sprites', all of them while a
// box sprite isn't known - src/rh_theme.c calls it only for those, the battle copies some 750 single sprites a frame)
static u32 sSyncAt[4];
static u8 sBoxAt[MAX_PIECES];        // 1 + the OAM index of each piece's box sprite last seen (0: not known)
#define NO_BOX 255                    // (sBoxAt: looked for, not there)
static u16 sMoved[MAX_PIECES];       // the box sprite's third word where Insert moved it out of its own entry (0: it is in it)

// each overlay goes in front of its box sprite: a free OAM entry with a lower index (drawn on top). Done after every
// copy of the game's sprites to the hardware, so harmless again: a box whose overlay is already in is left alone.
static u32 SlotOf(u32 tile)
{
    u32 s;
    for (s = 0; s < MAX_PIECES && !(sPiece[s].tile == tile && sPiece[s].art != NO_ART && sPiece[s].sum); s++)
        ;
    return s;
}

static u32 OvlRow(u32 a2)
{
    return sRow2 != 0 && a2 >> 12 == sBoxRow2 ? sRow2 : sRow;
}

// the palette rows the boxes use, and the overlays' rows for them: ones no shown sprite uses
static void Rows(const u16 *idx, u32 n, u32 used)
{
    u32 k;
    for (sRow = 15; sRow > 2 && used & 1 << sRow; sRow--)
        ;
    if (sRow <= 2)
        sRow = 0;
    sRow2 = 0;
    sBoxRow = OAM[idx[0] * 4 + 2] >> 12;
    for (k = 1; k < n; k++)
        if ((sBoxRow2 = OAM[idx[k] * 4 + 2] >> 12) != sBoxRow)
        {
            for (sRow2 = sRow; sRow2 > 2 && (sRow2 == sRow || used & 1 << sRow2); sRow2--)
                ;
            if (sRow2 <= 2)
                sRow2 = 0;
            break;
        }
}

// the overlays' colours, from the box rows as they are now
static void Colours(void)
{
    if (sRow == 0)
        return;
    OBJ_PAL[sRow * 16 + 14] = (u16)Faded(TEXT_COLOUR, sBoxRow);
    OBJ_PAL[sRow * 16 + 2] = (u16)Faded(SHADOW_COLOUR, sBoxRow);
    if (sRow2 == 0)
        return;
    OBJ_PAL[sRow2 * 16 + 14] = (u16)Faded(TEXT_COLOUR, sBoxRow2);
    OBJ_PAL[sRow2 * 16 + 2] = (u16)Faded(SHADOW_COLOUR, sBoxRow2);
}

// right after each of the game's copies of its sprites' colours (worked out in the main loop only, the text was a step
// behind a box that flashed). Only while an overlay is on the screen: the nickname screen after a catch has its own
// colours in those rows
void RH_HpColour(void)
{
    u32 s, shift = 5 + (*(vu32 *)0x04000000 >> 20 & 3);
    if (sRow == 0 || !IsHpRow(sBoxRow))
        return;
    for (s = 0; s < MAX_PIECES; s++)
    {
        u32 j = sPut[s] - 1u;
        if (j < 128 && (OAM[j * 4] & 0x300) != 0x200 && (OAM[j * 4 + 2] & 1023) == OVL_SLOT(s))
        {
            Colours();
            return;
        }
    }
}

// a box now shows row r: a new one gets its overlay row at once (Rows, in the main loop, a few frames later: the first
// step of a level-up's flash left the text white)
static void BoxRow(u32 r)
{
    u32 i, used = 0;
    if (r == sBoxRow || sRow == 0 || (sRow2 != 0 && r == sBoxRow2))
        return;
    for (i = 0; i < 128; i++)
        if ((OAM[i * 4] & 0x300) != 0x200)
            used |= 1 << (OAM[i * 4 + 2] >> 12);
    for (i = sRow; i > 2 && (i == sRow || used & 1 << i); i--)
        ;
    if (i <= 2)
        sBoxRow = r;                       // (none free: all the boxes' text goes with this one)
    else
    {
        sRow2 = i;
        sBoxRow2 = r;
    }
    Colours();
}

// overlay j as far back as its box sprite (third word a2): the game puts the box behind the level-up window's layer, its
// text showed through the window
static void SetPrio(u32 j, u32 a2)
{
    u32 o = OAM[j * 4 + 2], c = (o & 0x03FF) | (a2 & 0x0C00) | OvlRow(a2) << 12;
    if (c != o)
        OAM[j * 4 + 2] = (u16)c;
}

static void Insert(u32 shift, const u16 *idx, u32 n)
{
    u32 k, j, s, seen = 0;
    // overlays left from earlier frames (a box that moved or went away): hidden; so is a second one of the same box
    // sprite (they used up the free entries in front of the boxes)
    for (j = 0; j < 128; j++)
    {
        u32 t = OAM[j * 4 + 2] & 1023;
        if ((OAM[j * 4] & 0x300) == 0x200 || (OAM[j * 4] & 255) == 192 || t < OVL_SLOT(MAX_PIECES - 1) || t > OVL_SLOT(0))
            continue;
        for (k = 0; k < n; k++)
            if (OAM[idx[k] * 4] == OAM[j * 4] && OAM[idx[k] * 4 + 1] == OAM[j * 4 + 1]
                && OVL_SLOT(SlotOf(OAM[idx[k] * 4 + 2] & 1023)) == t && j < idx[k])
                break;
        s = (OVL_SLOT(0) - t) / (0x800 >> shift);
        if (k == n || seen & 1 << s)
        {
            OAM[j * 4] = 0x200;
            continue;
        }
        seen |= 1 << s;
        if (sPut[s] != j + 1)
        {
            sPut[s] = (u8)(j + 1);
            sBoxAt[s] = 0;
            sSyncAt[0] = sSyncAt[1] = sSyncAt[2] = sSyncAt[3] = 0xFFFFFFFF;
        }
    }
    for (k = 0; k < n; k++)
    {
        u32 at = idx[k], a0 = OAM[at * 4], a1 = OAM[at * 4 + 1], a2 = OAM[at * 4 + 2];
        // (its overlay by the box sprite's graphics, not by order: a copy may hold only some of the sprites)
        s = SlotOf(a2 & 1023);
        // (nor for a box parked below the screen, Check Moves and the summary: its overlay's entry there counts as free
        // like every parked one, so all four took the same one and pushed each other out on each of the game's copies)
        if (s == MAX_PIECES || sRow == 0 || (a0 & 255) == 192)
            continue;
        for (j = 0; j < at; j++)
            if ((OAM[j * 4 + 2] & 1023) == OVL_SLOT(s) && OAM[j * 4] == a0 && OAM[j * 4 + 1] == a1)
                break;
        if (j < at)
        {
            SetPrio(j, a2);
            continue;
        }
        sMoved[s] = 0;
        for (j = 0; j < at && !Free(j); j++)
            ;
        if (j == at)
        {
            // no free entry in front of it (busy screens, e.g. Check Moves with four moves): the box sprite moves
            // to a free entry behind and its overlay takes the box's place, still in front of it
            // (the last one: the game writes its sprites in order, a free entry near the front is written right after)
            for (j = 127; j > at && !Free(j); j--)
                ;
            if (j == at)
                continue;
            OAM[j * 4] = (u16)a0;
            OAM[j * 4 + 1] = (u16)a1;
            OAM[j * 4 + 2] = (u16)a2;
            sMoved[s] = (u16)a2;
            j = at;
        }
        OAM[j * 4] = (u16)a0;
        OAM[j * 4 + 1] = (u16)a1;
        OAM[j * 4 + 2] = (u16)((a2 & 0x0C00) | OvlRow(a2) << 12 | OVL_SLOT(s));
        sPut[s] = (u8)(j + 1);
        sSyncAt[0] = sSyncAt[1] = sSyncAt[2] = sSyncAt[3] = 0xFFFFFFFF;
        sBoxAt[s] = 0;                    // (its box sprite: found by RH_HpSync's next full look)
    }
}

// every frame after the game's vertical-blank copies (theme task, vwait queue): find the boxes' art, copy their text
// into the overlays' graphics, put the overlays in
void RH_HpText(void)
{
    u32 dispcnt = *(vu32 *)0x04000000, shift = 5 + (dispcnt >> 20 & 3), i, k, n, used, search = 0;
    u16 idx[MAX_PIECES];
    const u8 *chr[MAX_PIECES];
    if (!(dispcnt & 0x10) || shift < 6 || (n = Boxes(shift, idx, chr, &used)) == 0)
    {
        sRow = sRow2 = 0;
        return;
    }                                                         // (OBJ VRAM not 1D 64 KB: not the battle's top screen)
    for (k = 0; k < n; k++)
    {
        u32 a2 = OAM[idx[k] * 4 + 2];
        if (sPiece[k].tile != (a2 & 1023))
        {
            sPiece[k].art = NO_ART;                           // (another sprite: find its art again)
            sPiece[k].sum = 0;
        }
        sPiece[k].tile = a2 & 1023;
        if (sPiece[k].art == NO_ART)
            search = 1;
    }
    // new box sprites: their art (the boxes appear during the battle's intro)
    if (search)
        MatchArt(chr, n);
    for (k = 0; k < n; k++)
    {
        const u32 *w = (const u32 *)chr[k];
        u32 sum, h0 = 1, h1 = 2, h2 = 3, h3 = 4;
        if (sPiece[k].art == NO_ART)
            continue;
        // (4 independent lanes, 8 words a step: the one serial multiply chain over all 2 KB of each box sprite every
        // frame took ~7 scanlines a frame in battle)
        for (i = 0; i < 512; i += 8)
        {
            u32 x0 = w[i], x1 = w[i + 1], x2 = w[i + 2], x3 = w[i + 3], x4 = w[i + 4], x5 = w[i + 5], x6 = w[i + 6], x7 = w[i + 7];
            h0 = h0 * 31 + x0; h1 = h1 * 37 + x1; h2 = h2 * 41 + x2; h3 = h3 * 43 + x3;
            h0 = h0 * 31 + x4; h1 = h1 * 37 + x5; h2 = h2 * 41 + x6; h3 = h3 * 43 + x7;
        }
        sum = (h0 ^ h1 * 3 ^ h2 * 5 ^ h3 * 7) | 1;           // (never 0: 0 = no text copied yet, SlotOf)
        if (sPiece[k].sum != sum)
        {
            // what the game drew changed: copy its text again
            vu32 *ovl = (vu32 *)(OBJ_VRAM + (OVL_SLOT(k) << shift));
            const u8 *m = sArt[sPiece[k].art].mask;
            const u32 *src = (const u32 *)chr[k];
            u32 t, r;
            for (t = 0; t < 64; t++)
                for (r = 0; r < 8; r++)
                {
                    // the row's text pixels: 14/2 where the box art isn't (same layout as the box sprite)
                    u32 w = src[t * 8 + r];
                    ovl[t * 8 + r] = w & Nibbles(Bits14or2(w) & ~m[MASK_BYTE(t, r)]);
                }
            sPiece[k].sum = sum;
        }
    }
    // the overlays' palette rows and colours
    Rows(idx, n, used);
    if (sRow == 0)
        return;
    Colours();
    Insert(shift, idx, n);
}

// right after every copy of the game's sprites to the hardware (the theme's OAM loader hook): the overlays back in
void RH_HpOam(void)
{
    u32 dispcnt = *(vu32 *)0x04000000, shift = 5 + (dispcnt >> 20 & 3), n, used;
    u16 idx[MAX_PIECES];
    const u8 *chr[MAX_PIECES];
    if (!(dispcnt & 0x10) || shift < 6 || sRow == 0 || (n = Boxes(shift, idx, chr, &used)) == 0)
        return;
    Rows(idx, n, used);
    if (sRow == 0)
        return;
    Colours();
    Insert(shift, idx, n);
}

// after the sprite library's own OAM copies (moving sprites between the game's full copies, theme's hook): each
// overlay put in earlier takes its box sprite's new position, or goes away with it
// (returns whether an overlay put in was overwritten by the copy: then they go in again, RH_HpOam)
u32 RH_HpSync(u32 offset, u32 size)
{
    BOOL parked;
    u32 s, i, n, shift = 5 + (*(vu32 *)0x04000000 >> 20 & 3), lost = 0, a = offset / 8, b = (offset + size + 7) / 8;
    for (s = 0; s < MAX_PIECES; s++)
    {
        u32 j = sPut[s] - 1u, bx = sBoxAt[s] - 1u;
        // (only where this copy wrote the overlay's entry or its box sprite's: the battle's sprite library copies single
        // sprites ~500 times a frame, a look at all 128 for each piece every time cost the battle's intro frames)
        if (j < 128 && bx < 128 && !(j >= a && j < b) && !(bx >= a && bx < b))
            continue;
        if (j < 128 && (OAM[j * 4 + 2] & 1023) != OVL_SLOT(s))
        {
            // (the game wrote the box sprite's own entry: the one Insert had moved it to is no longer it)
            if (sMoved[s] != 0 && bx < 128 && bx != j && OAM[bx * 4 + 2] == sMoved[s])
                OAM[bx * 4] = 0x200;
            sMoved[s] = 0;
            lost = 1;
            sPut[s] = 0;
        }
        if (j >= 128 || (OAM[j * 4 + 2] & 1023) != OVL_SLOT(s))
            continue;
        // (a box sprite looked for before and not there: it can only be among the entries just written - a look at all
        // of them on each of the 125 single copies made Check Moves with four moves run at 12 frames a second)
        i = sBoxAt[s] == NO_BOX ? a : 0;
        n = sBoxAt[s] == NO_BOX && b < 128 ? b : 128;
        // (one parked below the screen: only if this copy put it there - when the box moves on to another entry, an old
        // parked one of its is still around, and its text was gone for two frames of the level-up's flash)
        parked = FALSE;
        for (; i < n; i++)               // (the box sprite: 64x64; the game also has smaller sprites on its tiles)
            if (i != j && (OAM[i * 4 + 2] & 1023) == sPiece[s].tile && (OAM[i * 4] & 0x300) != 0x200
                && OAM[i * 4] >> 14 == 0 && OAM[i * 4 + 1] >> 14 == 3)
            {
                if ((OAM[i * 4] & 255) != 192)
                    break;
                if (i >= a && i < b)
                    parked = TRUE;
            }
        if (i >= n)
            i = 128;
        if (i == 128 && !parked && sMoved[s] != 0)
        {
            // the entry Insert moved the box sprite to was used by the game: another free one (the box is still shown, its
            // own entry - the overlay's now - hasn't been written)
            for (i = 127; i > j && !Free(i); i--)
                ;
            if (i == j)
                i = 128;
            else
            {
                OAM[i * 4] = OAM[j * 4];
                OAM[i * 4 + 1] = OAM[j * 4 + 1];
                OAM[i * 4 + 2] = sMoved[s];
            }
        }
        if (i == 128)
        {
            OAM[j * 4] = 0x200;
            sBoxAt[s] = NO_BOX;
            if (parked)
                sPut[s] = 0;                // (Insert)
        }
        else
        {
            OAM[j * 4] = OAM[i * 4];
            OAM[j * 4 + 1] = OAM[i * 4 + 1];
            BoxRow(OAM[i * 4 + 2] >> 12);
            SetPrio(j, OAM[i * 4 + 2]);
            sBoxAt[s] = (u8)(i + 1);
        }
    }
    sSyncAt[0] = sSyncAt[1] = sSyncAt[2] = sSyncAt[3] = 0;
    for (s = 0; s < MAX_PIECES; s++)
    {
        u32 j = sPut[s] - 1u, bx = sBoxAt[s] - 1u;
        if (j >= 128)
            continue;
        if (bx >= 128)
            sSyncAt[0] = sSyncAt[1] = sSyncAt[2] = sSyncAt[3] = 0xFFFFFFFF;
        else
            sSyncAt[j >> 5] |= 1u << (j & 31), sSyncAt[bx >> 5] |= 1u << (bx & 31);
    }
    return lost;
}


// ---- moved from src/rh_theme.c (always-loaded space): battle only ----
void LONG_CALL SetIndex(u32 idx, u32 c);
#define GetIndex(idx) GetBuf(idx, FALSE)

// Battle move buttons. Their colours come from a table in battle overlay 6 (0x0221BA00), one 16-colour row per type
// (Normal first, then type 18 down to 1), copied into the palette by code: no palette file to theme.
// - FIGHT screen (owner's 61): inside dark, every type (entries 1, 13, 14), patched in the table once it is loaded.
// - Check Moves (owner's 72): the game draws all four buttons with sub BG row 12; the owner gave each button the
//   border of its move's type (entries 1, 2, 5, 6, 8 = the type row's 6, 7, 8, 5, 5). Each button's type comes from its
//   type icon (a word of its graphics, narc 8), and the button is re-pointed at a row of its own (12, 7, 8, 10:
//   unused on that screen), a copy of row 12 with those 4 colours.
#define OV6_MOVE_ROWS ((u16 *)0x0221BB4C)
static const u32 sIconWord[18] = {     // word 7 of each type's icon graphics, by type
    0xEFEFFFF8, 0xFFF33333, 0xF2EFFF22, 0xFEEFFFBB, 0xFFEFFEF4, 0xFFF55555, 0xF7777777, 0xFFEF3333, 0xEFFECCCC,
    0xFFFAAAAA, 0xFFF22222, 0x44EF4444, 0xFFEF2222, 0xF1EFFF11, 0xFEEEFFF8, 0x55555555, 0xFFEF4EF4, 0xAEFAAAAA,
};

// the table's inside colours (entries 1, 13, 14 of every type's row) darkened as soon as overlay 6 has loaded it:
// called every vertical blank by the theme (rhtheme/ RegTask) - the game copies the rows while loading the FIGHT
// screen, when the theme's main-loop task doesn't run
void RH_MoveTable(void)
{
    u16 *t = OV6_MOVE_ROWS;
    u32 i;
    if (t[0] != 0x75CD || t[2] != 0x6AD7 || t[9] != 0x7319 || t[1] != 0x7FFF)
        return;
    for (i = 0; i < 19; i++)
    {
        t[16 * i + 1] = 0x1084; t[16 * i + 13] = 0x0842; t[16 * i + 14] = 0x0C63;
    }
}

static u16 sRow12Orig[5], sRow12Set[5];     // (RH_BattleMoves: row 12 as it was, and as set for the first button)
static u32 sRow12Seen, sRow12On;
static u16 sRow12Last[5];
static u8 sRow12Held[5];

// The two big buttons of a question in battle (forget a move?, give up?, switch?): black with an outline in the button's
// own colour, as the owner's FIGHT and RUN are; their rows are FIGHT's and CANCEL's, those screens have them otherwise.
static u16 sTwoOrig[5];
static BOOL sTwoOn;
static void TwoButtons(void)
{
    static const u16 sIdx[5] = { 512 + 16 + 10, 512 + 64 + 5, 512 + 64 + 6, 512 + 64 + 7, 512 + 64 + 8 };
    static const u16 sCol[5] = { 0x1CFD, 0x1084, 0x0C63, 0x0842, 0x0421 };
    const vu16 *map = (const vu16 *)0x06206000;
    u32 a = map[5 * 32 + 2], b = map[14 * 32 + 2], i;
    // (the upper button's upper left part, up or pressed, and the lower one's below it)
    BOOL on = *(vu16 *)0x04001008 == 0x0C02 && (a == 0x1042 || a == 0x11C2) && b >> 12 == 4;
    if (!on && !sTwoOn)
        return;
    for (i = 0; i < 5; i++)
    {
        u32 c = GetIndex(sIdx[i]) & 0x7FFF;
        if (on && c != sCol[i])
        {
            sTwoOrig[i] = (u16)c;
            SetIndex(sIdx[i], sCol[i]);
        }
        else if (!on && c == sCol[i])
            SetIndex(sIdx[i], sTwoOrig[i]);
    }
    sTwoOn = on;
}

u32 RH_BattleMoves(void)
{
    // (entry 8: the border as the game draws it, the type's colour in any state of the screen; 1, 2, 5, 6: the
    // border as the owner's picture's tile patches draw it)
    // (learning a move with four known: a fifth button below for the new one, and the screen's background and header are in
    // row 8, that button's in 10 - Grass green all over the screen; rows 3 - 5 are not shown there)
    static const u8 sRows[2][5] = { { 12, 7, 8, 10 }, { 12, 7, 3, 4, 5 } }, sFrom[5] = { 6, 7, 8, 5, 5 }, sTo[5] = { 1, 2, 5, 6, 8 };
    u16 *t = OV6_MOVE_ROWS;
    vu16 *oam = (vu16 *)0x07000400, *map;
    u32 i, k, sh = 5 + (*(vu32 *)0x04001000 >> 20 & 3);
    u32 cmMap = 0, w5, five;
    const u8 *bRow;
    if (t[0] != 0x75CD || t[2] != 0x6AD7 || t[9] != 0x7319)      // (overlay 6 not loaded)
        return 0;
    if (t[1] == 0x7FFF)
        for (i = 0; i < 19; i++)
        {
            t[16 * i + 1] = 0x1084; t[16 * i + 13] = 0x0842; t[16 * i + 14] = 0x0C63;
        }
    TwoButtons();
    if (*(vu16 *)0x0400100C != 0x010A)                           // (sub BG2 of the battle party screens)
        return 0;
    map = (vu16 *)0x06200800;
    w5 = map[18 * 32 + 8] >> 12;
    five = w5 == 10 || w5 == 5;
    bRow = sRows[five];
    for (k = 0; k < 128; k++, oam += 4)
    {
        u32 a0 = oam[0], a1 = oam[1], x = a1 & 511, y = a0 & 255, b, ty, w;
        const u16 *row;
        if ((a0 & 0x300) == 0x200 || a0 >> 14 != 1 || a1 >> 14 != 2 || y < 48 || (y >= 144 ? !five : (x & 127) >= 64))
            continue;                  // (hidden, not a 32x16 icon, not on a button)
        w = *(vu32 *)(0x06600000 + ((oam[2] & 1023) << sh) + 28);
        for (ty = 0; ty < 18 && sIconWord[ty] != w; ty++)
            ;
        if (ty == 18)
            continue;
        b = y >= 144 ? 4 : (y >= 96) * 2 + (x >= 128);
        row = t + 16 * (ty ? 19 - ty : 0);
        for (i = 0; i < 16; i++)       // (only what differs: the game's fades keep working)
        {
            u32 c = GetIndex(512 + 12 * 16 + i);
            for (w = 0; w < 5; w++)
                if (sTo[w] == i)
                    c = row[sFrom[w]];
            if (GetIndex(512 + bRow[b] * 16 + i) != c)
                SetIndex(512 + bRow[b] * 16 + i, c);
        }
        for (i = 0; i < 6 * 16 && b != 0; i++)
        {
            vu16 *e = map + (6 + (b >> 1) * 6 + i / 16) * 32 + (b & 1) * 16 + i % 16;
            if (b == 4)
                e = map + (18 + i / 16) * 32 + 8 + i % 16;
            if (*e >> 12 == (b == 4 ? 10 : 12))
                *e = (u16)((*e & 0x0FFF) | bRow[b] << 12);
        }
        cmMap = (u32)map;
    }
    // row 12 is the first button's here and the big SHIFT panel's on the screen before: its colours back once that
    // screen's map is there (the panel had a blue border after a Water move's Check Moves). The colours to put back
    // are those seen before Check Moves came up, not a page's patches (marked, bit 15)
    if (cmMap != 0)
    {
        for (w5 = 0; w5 < 5; w5++)
            sRow12Set[w5] = (u16)GetIndex(512 + 12 * 16 + sTo[w5]);
        sRow12On = 31;
    }
    else if ((map[6 * 32] & 1023) != 0x168)
    {
        for (w5 = 0; w5 < 5; w5++)
        {
            u32 c = GetIndex(512 + 12 * 16 + sTo[w5]);
            if (c >> 15 & 1)
                continue;              // (a page's patch on it: looked at again once that is gone)
            if (!(sRow12On >> w5 & 1))
            {
                // (only once it stood for 8 runs: Check Moves' own colours are in a frame before its map)
                if (c != sRow12Last[w5])
                    sRow12Last[w5] = (u16)c, sRow12Held[w5] = 0;
                else if (sRow12Held[w5] < 8)
                    sRow12Held[w5]++;
                else
                    sRow12Orig[w5] = (u16)c, sRow12Seen |= 1u << w5;
            }
            else if (c == sRow12Set[w5] && (sRow12Seen >> w5 & 1))
                SetIndex(512 + 12 * 16 + sTo[w5], sRow12Orig[w5]);
            sRow12On &= ~(1u << w5);
        }
    }
    return five ? 0 : cmMap;
}

// the entry the theme looks for at the start of this overlay (0x023C4000)
const u32 gRhHpTextEntry[10] __attribute__((section(".init"))) = { 0x54504852, 0x31545854, (u32)RH_HpText, (u32)RH_HpOam,
    (u32)RH_HpSync, (u32)RH_BattleMoves, 0x4C424154, (u32)RH_MoveTable, (u32)sSyncAt,
    (u32)RH_HpColour };
