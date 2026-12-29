// Romhack: the AMOLED UI theme, the part loaded only while the theme is AMOLED (see include/rh/rh_theme_blob.h;
// the always-loaded hooks are in src/rh_theme.c). What it does: see src/rh_theme.c's top comment.
#include "../include/types.h"
#include "../include/rh/rh_coretable.h"
#include "../include/rh/rh_test.h"
#include "../include/rh/rh_theme_blob.h"

#define BufLive RH_BufLive
// (scripts/generate_ld.py exports every overlay 129 symbol as Thumb code, address | 1: data too. The compiler would
// take the mask off, sure an array's address is even: the address goes through an empty asm)
static inline struct RhPalBuf *ResidentData(const void *sym)
{
    u32 a = (u32)sym;
    __asm__("" : "+r"(a));
    return (struct RhPalBuf *)(a & ~1u);
}
#define sBufs ResidentData(gRhBufs)
extern u32 gRhHpReady;              // the battle overlay is loaded, all of it (src/rh_theme.c)
#define sHpReady (*(vu32 *)ResidentData(&gRhHpReady))
#define SafeAlloc RH_ThemeSafeAlloc
// A new screen's colours go into palette RAM in the vertical blank: ThemeTask runs early in the frame being drawn (line
// 32-66) and a screen change takes 60-180 lines, so colours written straight into palette RAM showed half old and half
// new (pressing FIGHT: a torn frame). While a screen changes (sPalMode) the theme's colours go only into the game's
// palette buffers, the entries marked (sPalDiff); RegTask then copies them from the game's faded buffer, in the same
// blank the game shows its own change in. (No room for a copy of palette RAM: the battle leaves about 1 KB.) An entry
// whose colour isn't its buffer's (no buffer, the battle HP boxes' straight loads) is written right away
static u32 sPalDiff[32], sPalMode, sPalRows;
static volatile u32 sPalCommit;
#define PAL ((vu16 *)0x05000000)
#define PAL_LIST 250                // (colours not their buffer's - no buffer: the battle's lower screen, the field menu's
static u32 sPalList[PAL_LIST], sPalListN;  // sprites, 137 at once - kept here: an entry at most once, its last colour)
static u8 sPalAt[1024];              // (the entries in the list)
static u32 *PalPending(u32 idx)
{
    return sPalAt[idx] != 0 ? &sPalList[sPalAt[idx] - 1] : NULL;
}
// the game's live palette buffers of the palette an entry is in: looked up once a pass, not for every colour (a page's 230
// colours, each through all 24 buffers a few times, took most of a frame)
static u32 sLvKey;
static u8 sLv[4][4], sLvN[4];
static u32 sPassNo;                 // (ThemeTask's runs, vertical blanks: when to look again)
static u32 LiveBufs(u32 idx)        // (how many; they are sLv[idx >> 8])
{
    static const u8 sPalOf[4] = { 0, 2, 1, 3 };        // (buffer id -> its 256 entries' place)
    u32 i, k;
    u8 n[4] = { 0, 0, 0, 0 };
    if (sLvKey != sPassNo + 1)
    {
        for (i = 0; i < PG_MAX_BUFS; i++)
            if (sBufs[i].unfaded != NULL && sBufs[i].id < 4 && BufLive(i))
            {
                k = sPalOf[sBufs[i].id];
                if (n[k] < 4)
                    sLv[k][n[k]++] = (u8)i;
            }
        for (k = 0; k < 4; k++)
            sLvN[k] = n[k];
        sLvKey = sPassNo + 1;
    }
    return sLvN[idx >> 8];
}
#define FOR_BUFS(i, idx) for (u32 q_ = 0, n_ = LiveBufs(idx); q_ < n_ && ((i) = sLv[(idx) >> 8][q_], 1); q_++)
static void PalW(u32 idx, u32 v)
{
    u32 *p = PalPending(idx);
    if (p != NULL)                  // (written before this frame: the last colour counts)
        *p = idx << 16 | (v & 0xFFFF);
    else if (sPalMode && GetBuf(idx, TRUE) == v)
        sPalDiff[idx >> 5] |= 1u << (idx & 31);
    else if (sPalMode && sPalListN < PAL_LIST)
    {
        sPalList[sPalListN++] = idx << 16 | (v & 0xFFFF);
        sPalAt[idx] = (u8)sPalListN;
    }
    else
        PAL[idx] = (u16)v;
}
// what palette RAM will hold once the waiting colours are in
static u32 PalR(u32 idx)
{
    u32 *p = PalPending(idx);
    return p != NULL ? *p & 0xFFFF : PAL[idx];
}
static void SetIndexB(u32 idx, u32 c)        // (SetIndex, src/rh_theme.c, through PalW)
{
    u32 i, off = idx & 255;
    if (!sPalMode)
    {
        SetIndex(idx, c);
        return;
    }
    FOR_BUFS(i, idx)
        if (off * 2 < sBufs[i].size)
        {
            ((u16 *)sBufs[i].unfaded)[off] = (u16)c;
            ((u16 *)sBufs[i].faded)[off] = (u16)c;
        }
    PalW(idx, c);
}
static void SetIndexNow(u32 idx, u32 c) { SetIndex(idx, c); }   // (RegTask: straight in, the vertical blank)
#define SetIndex SetIndexB

// ---- game functions (arm9) ----
#define Heap_Alloc            ((void *(*)(u32, u32))(0x0201AA8C | 1))
#define Heap_AllocAtEnd       ((void *(*)(u32, u32))(0x0201AACC | 1))
#define Heap_Free             ((void (*)(void *))(0x0201AB0C | 1))
#define GetNarcMemberSize     ((u32 (*)(u32, s32))(0x020075BC | 1))
#define ReadWholeNarcMember   ((void (*)(void *, u32, s32))(0x02007508 | 1))   // hooked: RH_ReadWholeNarcMemberByIdPair
#define NARC_GetMemberSize    ((u32 (*)(void *, s32))(0x020077E8 | 1))
#define ReadFromNarcInternal  ((void (*)(void *, const char *, s32, u32, u32))(0x0200732C | 1))
#define AllocReadFromNarcInternal ((void *(*)(const char *, s32, u32, u32, u32, BOOL))(0x0200740C | 1))
#define NARC_ReadWholeMember  ((void (*)(void *, s32, void *))(0x0200778C | 1))
#define MI_UncompressLZ8      ((void (*)(const void *, void *))0x020D4BE8)          // ARM
#define FS_InitFile           ((void (*)(void *))0x020D7F98)                        // ARM
#define FS_OpenFile           ((BOOL (*)(void *, const char *))0x020D8278)          // ARM
#define FS_CloseFile          ((BOOL (*)(void *))0x020D82C0)                        // ARM
#define FS_ReadFile           ((s32 (*)(void *, void *, s32))0x020D83CC)            // ARM
#define FS_SeekFile           ((BOOL (*)(void *, s32, u32))0x020D83DC)              // ARM
#define sNarcFileList         ((const char *const *)0x0210F210)

#define NARC_SIZE    0x54
#define FSFILE_SIZE  0x48
#define NARC_ID(n)   (*(u16 *)((u8 *)(n) + 0x52))     // romhack: spare struct bytes
#define NARC_UNKNOWN 0xFFFF

// Pokemon / item / title art: never themed, not counted for the screen contexts below
static const u16 sArt[] = { 4, 114, 194, 195, 18, 20, 69, 46, 174, 264, 81 };

static BOOL IsArt(u32 narcId)
{
    u32 i;
    if (narcId == NARC_UNKNOWN)
        return TRUE;
    for (i = 0; i < NELEMS(sArt); i++)
        if (narcId == sArt[i])
            return TRUE;
    return FALSE;
}

// Screen contexts. The owner coloured the same palette entry differently on different screens (white text on one,
// a black panel on another), so a palette can have one version per screen. The game doesn't say which screen is
// loading, but every screen loads its palettes in the same order: the palette read just before identifies it.
// sPrevious = a hash of the last themed palette read (whole non-art files, and partial reads of table files).
static u16 sPrevious;
static u16 sBase;           // the same of the last one that isn't a font (archive 16): FONT_BASE versions of the fonts
#define FONT_BASE 0x10000

static u32 NextContext(u32 narcId, s32 fileId)
{
    u32 ctx = sPrevious;
    sPrevious = (u16)(narcId * 0x9E37 + (u32)fileId * 0x79B9);
    if (narcId != 16)
        sBase = sPrevious;
    return ctx;
}

#if RH_TEST
// Colour-id mode (test only; tools/rh/amoled reads it): each palette read takes slots of 256 colours, colour =
// slot << 8 | index, and the log says which archive / file / part of 256 / screen context each slot is. The capture
// tools match screenshots taken this way with the owner's edited ones.
// (The log lives on the system heap, allocated on first use: overlay 129 has no room for it. The tools find it by
// its two magic words, "RHPD" and its complement.)
struct RhPalLog { u32 magic, magic2, count; u16 narc[64], file[64], ctx[64]; };
static struct RhPalLog *sLog;

// colours [first, first + n) of a palette file
static void IdColours(u32 narcId, s32 fileId, u32 first, u16 *colors, u32 n, u32 ctx)
{
    u32 i, slot = 0;
    if (sLog == NULL)
    {
        sLog = Heap_Alloc(0, sizeof(struct RhPalLog));
        if (sLog == NULL)
            return;
        sLog->magic = 0x52485044;
        sLog->magic2 = ~sLog->magic;
        sLog->count = 0;
    }
    for (i = 0; i < n; i++)
    {
        if (i == 0 || ((first + i) & 255) == 0)
        {
            slot = sLog->count++ & 63;
            sLog->narc[slot] = (u16)narcId;
            sLog->file[slot] = (u16)(fileId | ((first + i) >> 8) << 12);
            sLog->ctx[slot] = (u16)ctx;
        }
        colors[i] = (u16)(slot << 8 | ((first + i) & 255));
    }
}
#endif

// data/rh_amoled.bin (tools/rh/gen_rh_amoled.py): "RHA4", entry count, a bit mask of the archives in it (320 bits),
// then the entries { u32 narc << 16 | file, u32 screen context (0xFFFFFFFF: any screen), u32 offset of the colours,
// u32 colour count | where the colours start in the palette file << 16 } sorted. Every palette
// file of the UI archives is in it once for any screen, plus a version for each screen the owner coloured it
// differently on.
#define AM_MAGIC   0x34414852
#define AM_HEADER  48
#define AM_ANY     0xFFFFFFFF
static u32 sArcMask[10];
static u32 *sAmBlocks;      // the table's entries in blocks of AM_BLOCK: each block's first (key, context), read once
static u32 sAmCount;
static u32 *sAmCache;       // the block read last (a screen loads files of one archive one after another), sAmCacheB
static u32 *sAmFile;        // the table, open
#define AM_BLOCK 32
// (their memory is the blob's own: asked from the system heap - 20 KB kept free for the game - a battle had none left
// for them, and every palette file came in with the Default theme's colours)
#define AM_MAX_BLOCKS 80
static u32 sAmFileMem[0x48 / 4], sAmCacheMem[AM_BLOCK * 4], sAmBlocksMem[AM_MAX_BLOCKS * 2];

// Opens the table and looks (narc, file, context) up: the file position of its colours (the table stays open), or 0
// (closed). With the blocks' first keys in memory: one read of the block, one of the entry's header.
struct RhScreenSig { u32 magic, sig, shown, patches, rows, dbg, calls, callsNow, bytes, t[16]; };   // (t: test builds - scanlines spent in ThemeTask, RegTask, ThemeOam, ThemeRead, ThemePltt, summed)
extern struct RhScreenSig gRhScreenSig;
static BOOL sPalDirty;      // (a palette load since ApplyRows last ran: its rows looked for again only then)
#if RH_TEST && defined(RH_TIMERS)        // (scanline timers: built only with RH_TIMERS - they cost space on the system heap)
#define RH_TIMED (gRhScreenSig.dbg & 4096)    // (test tools: the timers on - dbg bit 12; off they cost nothing)
#define RH_S0() u32 s0_ = RH_TIMED ? *(vu16 *)0x04000006 : 0
#define RH_LINES(a, b) ((b) >= (a) ? (b) - (a) : (b) + 263 - (a))   // (scanlines from VCOUNT a to b: no division)
#define RH_S1(i) do { if (RH_TIMED) { u32 s1_ = *(vu16 *)0x04000006; gRhScreenSig.t[i] += RH_LINES(s0_, s1_); s0_ = s1_; } } while (0)
#else
#define RH_S0() do { } while (0)
#define RH_S1(i) do { } while (0)
#endif
static u32 sAmCacheB = 0xFFFFFFFF;
static u32 AmoledFind(u32 *file, u32 narcId, s32 fileId, u32 ctx, u32 *start, u32 *count)
{
    u32 hdr[12], key = narcId << 16 | (u32)fileId, i, b, n, *e;
    if (narcId >= 320 || (sAmBlocks != NULL && !(sArcMask[narcId >> 5] & 1u << (narcId & 31))))
        return 0;
    if (sAmFile == NULL)                       // (opened once, kept open: opening by path costs a directory search)
    {
        sAmFile = sAmFileMem;
        FS_InitFile(sAmFile);
        if (!FS_OpenFile(sAmFile, "data/rh_amoled.bin"))
        {
            sAmFile = NULL;
            return 0;
        }
    }
    file = sAmFile;
    if (sAmBlocks == NULL)
    {
        FS_SeekFile(file, 0, 0);
        if (FS_ReadFile(file, hdr, AM_HEADER) != AM_HEADER || hdr[0] != AM_MAGIC)
            goto none;
        for (i = 0; i < 10; i++)
            sArcMask[i] = hdr[2 + i];
        n = hdr[1];
        if (n > AM_MAX_BLOCKS * AM_BLOCK)      // (gen_rh_amoled.py stops before that)
            goto none;
        sAmCache = sAmCacheMem;
        sAmBlocks = sAmBlocksMem;
        for (b = 0; b * AM_BLOCK < n; b++)
        {
            FS_SeekFile(file, AM_HEADER + b * AM_BLOCK * 16, 0);
            FS_ReadFile(file, sAmBlocks + b * 2, 8);
        }
        sAmCount = n;
    }
    // the last block starting at or before (key, ctx); then the entry in it
    for (b = 0; (b + 1) * AM_BLOCK < sAmCount
         && (sAmBlocks[b * 2 + 2] < key || (sAmBlocks[b * 2 + 2] == key && sAmBlocks[b * 2 + 3] <= ctx)); b++)
        ;
    n = sAmCount - b * AM_BLOCK < AM_BLOCK ? sAmCount - b * AM_BLOCK : AM_BLOCK;
    if (b != sAmCacheB)
    {
        FS_SeekFile(file, AM_HEADER + b * AM_BLOCK * 16, 0);
        FS_ReadFile(file, sAmCache, n * 16);
        sAmCacheB = b;
    }
    for (i = 0, e = sAmCache; i < n; i++, e += 4)
        if (e[0] == key && e[1] == ctx)
        {
            *count = e[3] & 0xFFFF;
            *start = e[3] >> 16;
            return e[2];
        }
none:
    return 0;
}

// A read of bytes [offset, offset + size) of a palette file landed at dst: swap the colours in it for the theme's.
// whole: a whole file (its screen context was counted by the caller: ctx); else a partial read: some screens read
// only a few colours of a palette file, e.g. the battle move buttons' type colours (counted here when the file is a
// UI palette).
static void ThemeRead_(u32 narcId, s32 fileId, u32 offset, u32 size, u8 *dst, BOOL whole, u32 ctx);
static void ThemeRead(u32 narcId, s32 fileId, u32 offset, u32 size, u8 *dst, BOOL whole, u32 ctx)
{
#if RH_TEST
    RH_S0();
    ThemeRead_(narcId, fileId, offset, size, dst, whole, ctx);
    RH_S1(3);
#else
    ThemeRead_(narcId, fileId, offset, size, dst, whole, ctx);
#endif
}
static void ThemeRead_(u32 narcId, s32 fileId, u32 offset, u32 size, u8 *dst, BOOL whole, u32 ctx)
{
    sPalDirty = TRUE;
    u32 *file = NULL;
    u32 theme = RHCT_UiTheme(), pos, start, count, a, b;
    if (size == 0 || (theme != RH_THEME_AMOLED && theme != RH_THEME_IDS))
        return;
#if RH_TEST
    if (gRhScreenSig.dbg & 512)                // (test tools: the palette files' theme colours off - timing tests)
        return;
#endif
    pos = AmoledFind(file, narcId, fileId, AM_ANY, &start, &count);
    if (pos == 0)
        return;
    if (!whole)
        ctx = NextContext(narcId, fileId);
    a = offset > start ? offset : start;
    b = offset + size < start + count * 2 ? offset + size : start + count * 2;
#if RH_TEST
    if (theme == RH_THEME_IDS)
    {
        if (a < b && !((a - start) & 1))
            IdColours(narcId, fileId, (a - start) / 2, (u16 *)(dst + a - offset), (b - a) / 2, ctx);
        return;
    }
#endif
    // this screen's version of the palette, if the owner coloured it differently here (else the one found above)
    {
        u32 s2, c2, p2 = AmoledFind(file, narcId, fileId, ctx, &s2, &c2);
        if (p2 != 0)
            pos = p2;
        // (fonts: a screen that writes with the font's fill colour has its own version of them)
        if (narcId == 16 && (p2 = AmoledFind(file, narcId, fileId, FONT_BASE | sBase, &s2, &c2)) != 0)
            pos = p2;
    }
    if (a < b && !((a - start) & 1))
    {
        file = sAmFile;
        FS_SeekFile(file, pos + a - start, 0);
        FS_ReadFile(file, dst + a - offset, (b - a) & ~1u);
    }
}

// Colours some screens write by code (not from a palette file): constants in their overlays' literal pools, swapped
// in RAM while the overlay is loaded (each palette load checks; the code next to the constant must be the expected
// one, so another overlay at the same address is never touched). The overlay comes back from the ROM unchanged.
struct CodeColour { u32 addr; u16 vanilla, amoled; u32 guard; u16 guardValue; };
static const struct CodeColour sCodeColours[] = {
    // main menu (ov74): window fill (palette 1 colour 15) and the bottom screen's backdrop
    { 0x02227ACC, 0x6B5A, 0x0000, 0x02227822, 0x8001 },
    { 0x02227CB8, 0x6B5A, 0x0000, 0x02227C6A, 0x87D0 },
    { 0x02228B84, 0x7D8C, 0x0000, 0x02228A6E, 0x8001 },
    { 0x0222AC18, 0x7D8C, 0x0000, 0x0222ABC6, 0x8001 },
    // field menu, cursor mode (opened with X): G2S_SetBlendAlpha(0, 0x23, 6, 9) every frame dims the buttons through
    // their semi-transparent sprites; the owner's design has no dimming (the register patch lost the race every other
    // frame: the game sets it after the theme's tasks). An instruction: "movs r2, #0x23" -> "movs r2, #0" (plane 2
    // none), guarded by the next one ("movs r3, #6")
    { 0x0225A9A2, 0x2223, 0x2200, 0x0225A9A4, 0x2306 },
    // the VS Recorder's opening screen: one colour all over, by the recorder's colour (green, pink, grey, yellow, red)
    { 0x02244E94, 0x1642, 0x0460, 0x02244E90, 0x0088 },
    { 0x02244E98, 0x357F, 0x0823, 0x02244E90, 0x0088 },
    { 0x02244E9C, 0x3DEF, 0x0842, 0x02244E90, 0x0088 },
    { 0x02244EA0, 0x031F, 0x0043, 0x02244E90, 0x0088 },
    { 0x02244EA4, 0x00BC, 0x0003, 0x02244E90, 0x0088 },
    { 0x02244EA8, 0x0131, 0x0022, 0x02244E90, 0x0088 },
    { 0x02244EAC, 0x023F, 0x0043, 0x02244E90, 0x0088 },
};
#define DC_FlushRange_      ((void (*)(void *, u32))0x020D2894)       // ARM
#define IC_InvalidateRange_ ((void (*)(void *, u32))0x020D28D0)       // ARM

static void ThemeCodeColours(void)
{
    u32 i;
    for (i = 0; i < NELEMS(sCodeColours); i++)
    {
        const struct CodeColour *c = &sCodeColours[i];
        if (*(u16 *)c->guard == c->guardValue && *(u16 *)c->addr == c->vanilla)
        {
            *(u16 *)c->addr = c->amoled;
            DC_FlushRange_((void *)(c->addr & ~31u), 32);        // (code: the CPU must fetch the new instruction)
            IC_InvalidateRange_((void *)(c->addr & ~31u), 32);
        }
    }
}

// The party screen's level-up window (Rare Candy; the main program's 0x0207DDFC) is written in palette row 0, whose white
// is the names' as well: its paper stayed white. In the message box's row 13 it has that box's colours. The window's row
// takes one more instruction; the two "add r1, sp, #0x24" before it become one in r6 (saved by the function, set again
// before it is used). Put back when the theme is not on: this code is never loaded again.
static void LevelUpWindow(BOOL on)
{
    static const u16 code[2][12] = {
        { 0xA909, 0x8108, 0xA909, 0x8148, 0x2301, 0x2126, 0x9300, 0x200E, 0x9001, 0x200C, 0x9002, 0x2200 },
        { 0xAE09, 0x8130, 0x8170, 0x2301, 0x2126, 0x9300, 0x200E, 0x9001, 0x200C, 0x9002, 0x200D, 0x9003 },
    };
    u16 *c = (u16 *)0x0207DE52;
    u32 i;
    if (c[0] == code[on][0] || c[0] != code[!on][0] || c[17] != (on ? 0x9203 : 0x2200))
        return;
    for (i = 0; i < 12; i++)
        c[i < 2 ? i : i + 5] = code[on][i];
    c[17] = on ? 0x2200 : 0x9203;
    DC_FlushRange_((void *)0x0207DE40, 64);
    IC_InvalidateRange_((void *)0x0207DE40, 64);
}

// Screen fingerprint: some screens show a palette that another screen loaded (Pokedex pages, battle menus, bag
// pockets...), and the owner coloured it differently on each. A hash of the background tile maps of both screens
// says which one is showing; it is worked out every frame (AMOLED only) by a task on the main queue.
// the "vwait" queue: run by the main loop right after the screen's vertical-blank callback (which copies the game's
// palettes, tile maps and sprites to the hardware), so the theme's changes are in before the frame is drawn
#define SysTask_CreateOnVWaitQueue ((void *(*)(void (*)(void *, void *), void *, u32))(0x0200E374 | 1))
#define SysTask_CreateOnVBlankQueue ((void *(*)(void (*)(void *, void *), void *, u32))(0x0200E33C | 1))
#define CreateSysTask_ ((void *(*)(void (*)(void *, void *), void *, u32))(0x0200E320 | 1))
struct RhScreenSig gRhScreenSig = { 0x47534852 /* "RHSG" */, 0, 0, 0, 0, 0, 0, 0, 0, { 0 } };   // (dbg, test builds: bit 0 no ThemeTask, 1 no RegTask, 2 no ThemeOam)   // (the test tools read it)
static BOOL sTaskMade;
static u32 *sPatch;         // the shown screen's tile patches (see TilePatches), one a VRAM word, sorted by address
static u32 sPatchCount;
static u16 *sPatchVal;      // each word as the theme left it (after sPatch's items, then what its pixels were, are), for the undo
#define PATCH_BYTES 10
#define PA(k)   ((k) & 0x3FFFFF)                                // (its word from 0x06000000)
#define PW(k)   ((vu16 *)(0x06000000 + PA(k) * 2))
static const u16 sNib[16] = { 0, 0xF, 0xF0, 0xFF, 0xF00, 0xF0F, 0xFF0, 0xFFF, 0xF000, 0xF00F, 0xF0F0, 0xF0FF, 0xFF00, 0xFF0F, 0xFFF0, 0xFFFF };
#define PM(k)   sNib[(k) >> 22 & 15]                            // (its pixels)
#define PO(k)   sNib[(k) >> 26 & 15]                            // (those the theme changed)
#define PSPARE(k) ((k) >> 30 & 1)                              // (a tile of the theme's own, in VRAM the screen doesn't use: drawn over
                                                               // whatever another screen left there - Options opened in a Mart)
// the pixels (4 bits each) in which two words agree
static u32 NibSame(u32 a, u32 b)
{
    a ^= b;
    a |= a >> 1;
    a |= a >> 2;
    return (~a & 0x1111) * 15;
}
static u32 PatchOwn(u32 k, u32 m)      // (k with the changed pixels m)
{
    m &= 0x1111;
    return (k & 0x43FFFFFF) | ((m | m >> 3 | m >> 6 | m >> 9) & 15) << 26;
}
u32 sCmMap;                 // the battle Check Moves map re-pointed at its type rows (src/battle/rh_hptext.c), or 0

// Each map's quick checksum (as it is, theme's patches and all) and its part of the fingerprint: a map is fingerprinted
// the long way only when its checksum changes (they rarely do; every cell the long way each frame overran the
// vertical blank and slowed the game down)
// (the last 4 states of each map: the battle party screen's blinking cursor redraws its slots, two states in turn - read
// again in full each time, ~500 scanlines, the game missed a frame)
#define MAP_WAYS 4
static u32 sMapQuick[8][MAP_WAYS], sMapHash[8][MAP_WAYS];
static u8 sMapWay[8];
// and its 6 region hashes (rows 0-7 / 8-15 / 16-23 x columns 0-15 / 16-31; palette bits left out, tile numbers as steps
// from the region's cell before): the shown screen's layer setup and regions, for FuzzyFind (tools/rh/amoled/sigpy.py)
static u16 sMapReg[8][MAP_WAYS][6];
static u32 sCurCfg;
// the game's map buffers about to be copied in the next vertical blank (EarlyTask): read in place of VRAM
static const u16 *sOvr[8];
static u16 sCurReg[48];
// the battle's command menu is about to show (EarlyTask): its two maps are copied while their layers are still off; the
// game turns those on (the second one behind, priority 3) at the start of its next step, which then loads for 10 frames
// before the theme gets a turn - the menu showed that long without its page. Fingerprinted as it will be
static u32 sMenuComes;      // (the layers that come: 0x300, or 0x100 in the Safari Zone and the Pal Park - no panels)
static u32 ScreenSig(void)
{
    u32 h = 2166136261u, eng, bg, i, lo, prev, nl = 0;
    sCurCfg = 2166136261u;
    for (eng = 0; eng < 2; eng++)
    {
        u32 io = eng ? 0x04001000 : 0x04000000, disp = *(vu32 *)io | (eng ? sMenuComes : 0);
        for (bg = 0; bg < 4; bg++)
        {
            u32 cnt, cm, q, hb;
            const vu16 *map;
            if (!(disp & (0x100u << bg)) || (bg == 0 && !eng && (disp & 8)))
                continue;           // (off, or the main engine's 3D layer: no tile map, what is there changes)
            cnt = *(vu16 *)(io + 8 + bg * 2) | (eng && bg == 1 && sMenuComes == 0x300 ? 3 : 0);
            map = (const vu16 *)((eng ? 0x06200000 : 0x06000000 + ((disp >> 27) & 7) * 0x10000) + ((cnt >> 8) & 31) * 0x800);
            h = (h ^ cnt ^ bg << 16 ^ eng << 20) * 16777619u;
            sCurCfg = (sCurCfg ^ cnt ^ bg << 16 ^ eng << 20) * 16777619u;
            // (multiplied, not just rotated: rows moved by a few rows must change it too)
            {
                // (4 independent lanes, 8 words a step: one serial multiply chain over every active map's 1.5 KB took
                // ~5 scanlines a frame)
                const vu32 *mw = (const vu32 *)(sOvr[eng * 4 + bg] != NULL ? sOvr[eng * 4 + bg] : map);
                u32 q0 = (u32)map ^ sCmMap, q1 = 0x9E3779B9u, q2 = 0x85EBCA6Bu, q3 = 0xC2B2AE35u;
                for (i = 0; i < 0x600 / 4; i += 8)
                {
                    u32 x0 = mw[i], x1 = mw[i + 1], x2 = mw[i + 2], x3 = mw[i + 3];
                    u32 x4 = mw[i + 4], x5 = mw[i + 5], x6 = mw[i + 6], x7 = mw[i + 7];
                    q0 = (q0 ^ x0) * 16777619u; q1 = (q1 ^ x1) * 16777619u; q2 = (q2 ^ x2) * 16777619u; q3 = (q3 ^ x3) * 16777619u;
                    q0 = (q0 ^ x4) * 16777619u; q1 = (q1 ^ x5) * 16777619u; q2 = (q2 ^ x6) * 16777619u; q3 = (q3 ^ x7) * 16777619u;
                }
                q = ((q0 * 3 ^ q1) * 5 ^ q2) * 7 ^ q3;
            }
            u32 mi = eng * 4 + bg, wy;
            for (wy = 0; wy < MAP_WAYS && sMapQuick[mi][wy] != q; wy++)
                ;
            if (wy < MAP_WAYS)
            {
                h = (h ^ sMapHash[mi][wy]) * 16777619u;
                for (i = 0; i < 6 && nl < 8; i++)
                    sCurReg[nl * 6 + i] = sMapReg[mi][wy][i];
                nl++;
                continue;
            }
            // tile patches on the map (palette numbers / tile numbers of cells, "map patches"): hashed as the game
            // drew them. The patches are sorted by address like the map: found once, then walked along with it
            {
                u32 a = ((u32)map - 0x06000000) / 2, k, hi = sPatchCount;
                lo = 0;
                while (lo < hi)
                {
                    k = (lo + hi) / 2;
                    if (PA(sPatch[k]) < a)
                        lo = k + 1;
                    else
                        hi = k;
                }
            }
            // tile numbers as steps from the cell before's (cells without a tile skipped): text windows get their
            // tiles where the game finds room (what was open before decides), the same screen must give the same
            // fingerprint
            const vu16 *rd = sOvr[eng * 4 + bg] != NULL ? (const vu16 *)sOvr[eng * 4 + bg] : map;
            cm = (u32)map == sCmMap;
            prev = 0;
            hb = 2166136261u;
            u32 hr[6] = { 2166136261u, 2166136261u, 2166136261u, 2166136261u, 2166136261u, 2166136261u };
            u16 pr[6] = { 0, 0, 0, 0, 0, 0 }, pf[6] = { 0, 0, 0, 0, 0, 0 };
            {
                // (a half row of 16 cells at a time: its region's hash and tile step in locals, the next patch's
                // address kept - a look at the patch list and the region arrays for every cell made a changed screen
                // take 120-170 scanlines to fingerprint; the hash is the same)
                u32 base = ((u32)map - 0x06000000) / 2, nextp = lo < sPatchCount ? PA(sPatch[lo]) : 0xFFFFFFFF, hrr, prr, c0;
                for (i = 0; i < 0x600 / 2; i += 16)
                {
                    u32 r = (i >> 8) * 2 + ((i & 31) >= 16), j;
                    hrr = hr[r]; prr = pr[r];
                    for (j = i, c0 = i + 16; j < c0; j++)
                    {
                        u32 e = rd[j], t, f, ft;
                        if (nextp <= base + j)
                        {
                            u32 a = base + j;
                            for (; lo < sPatchCount && PA(sPatch[lo]) < a; lo++)
                                ;
                            for (; lo < sPatchCount && PA(sPatch[lo]) == a; lo++)
                                // (only a word still as the theme left it: one the game has just drawn again - the
                                // battle's FIGHT button pressed - is the game's as it is)
                                if (rd[j] == sPatchVal[lo])
                                {
                                    const u16 *f_ = (const u16 *)(sPatch + sPatchCount) + lo;
                                    u32 m = PO(sPatch[lo]) & NibSame(e, f_[sPatchCount]);
                                    e = (e & ~m) | (f_[0] & m);
                                }
                            nextp = lo < sPatchCount ? PA(sPatch[lo]) : 0xFFFFFFFF;
                        }
                        f = e & 0x0FFF; ft = f & 0x3FF;
                        if (ft != 0)
                        {
                            if (prr == 0)
                                pf[r] = ft;
                            f = (f & ~0x3FFu) | ((ft - (prr != 0 ? prr : ft - 1)) & 0x3FF);   // (the region's first tile: any, text gets its tiles where there is room)
                            prr = ft;
                        }
                        hrr = (hrr ^ f) * 16777619u;
                        if (cm && j >= 12 * 16 && j < 36 * 16 && ((e >> 12) == 7 || (e >> 12) == 8 || (e >> 12) == 10))
                            e = (e & 0x0FFF) | 12u << 12;      // (as the game drew it: palette 12)
                        if ((t = e & 0x3FF) != 0)
                        {
                            e = (e & ~0x3FFu) | ((t - prev) & 0x3FF);
                            prev = t;
                        }
                        hb = (hb ^ e) * 16777619u;
                    }
                    hr[r] = hrr; pr[r] = (u16)prr;
                }
            }
            wy = sMapWay[mi]++ % MAP_WAYS;
            sMapQuick[mi][wy] = q;
            sMapHash[mi][wy] = hb;
            h = (h ^ hb) * 16777619u;
            for (i = 0; i < 6; i++)
            {
                sMapReg[mi][wy][i] = (u16)(hr[i] ^ hr[i] >> 16) ^ (u16)((pf[i] ^ pf[i] >> 4 ^ pf[i] >> 8) << 12);   // (its first tile: the top 4 bits, FuzzyScore)
                if (nl < 8)
                    sCurReg[nl * 6 + i] = sMapReg[mi][wy][i];
            }
            nl++;
        }
    }
    for (i = nl * 6; i < 48; i++)
        sCurReg[i] = 0;
    return h;
}

#define PaletteData_SetBuffers ((void (*)(void *, u32, void *, void *, u32))(0x0200310C | 1))

#define PG_MAGIC   0x47504852
#define PG_MAX     96
struct PgRow { u32 c[8]; u32 target; };
static u32 sLastSig;

static void ReplaceRows(u32 *w, u32 *end, struct PgRow *row, u32 n, u32 bloom)
{
    u32 i, j;
    for (; w + 8 <= end; w++)
    {
        if (!(bloom & 1u << (w[0] & 31)))
            continue;
        for (i = 0; i < n; i++)
        {
            if (w[0] != row[i].c[0] || row[i].target == i)
                continue;
            for (j = 1; j < 8 && w[j] == row[i].c[j]; j++)
                ;
            if (j == 8)
            {
                for (j = 0; j < 8; j++)
                    w[j] = row[row[i].target].c[j];
                w += 7;
                break;
            }
        }
    }
}

// Tile patches: where the owner gave pixels that share a palette entry different colours on one screen, those pixels'
// tile data (background or sprite VRAM, 4bpp) are pointed at a spare entry of the same palette row, which the
// screen's palette version colours. Each patch is one VRAM word: its number from 0x06000000 (bits 0-21), which of its 4
// pixels (22-25; 26-29: those the theme changed), then (each in a list of its own: sPatch + sPatchCount) the entries they
// had, the spare ones, and the word as the theme left it. Re-applied every frame while the screen shows (the game may redraw), undone
// when it changes.
static BOOL sPatchNew;           // (a new page's patches: not gone through yet)
static u32 sPatchDead;           // (one that didn't stick, its number + 1: no video memory there)
static void TilePatches(BOOL undo);
// The last screen's tile patches when the next one was recognised before it shows (EarlyTask): undone in the vertical
// blank that brings the new screen's maps, not while the old screen is still in the picture
static u32 *sOldPatch;
static u16 *sOldVal;
static u32 sOldCount;            // (0: undone; the memory is given back in the main loop, OldFree)
static u32 sOldBytes;            // (its memory: the page being loaded may count on it, PageAlloc)
static BOOL sOldWait;            // (undone after the game's map copies, ThemeBg: found before its maps show; else RegTask)
static struct ObjCopy *sOldObj;  // the last screen's sprite entries: its overlay sprites leave the same way (OldObjDone)
static u32 sOldObjCount;         // (0: done; the memory goes in the main loop, OldFree)
static void OldObjDone(void);
static BOOL sOvLeave;            // (the maps about to be copied are not the shown page's: its overlay sprites go with them)
static u32 sOvHid;               // (the overlay sprites hidden so, until the page is seen again or goes)
static void OverlaysHide(void);
static void OldUndo(void)
{
    u32 *p = sPatch, n = sPatchCount;
    u16 *v = sPatchVal;
    BOOL nw = sPatchNew;
    if (sOldCount == 0)
        return;
    sPatch = sOldPatch; sPatchVal = sOldVal; sPatchCount = sOldCount;
    TilePatches(TRUE);
    sPatch = p; sPatchVal = v; sPatchCount = n; sPatchNew = nw;
    sOldCount = 0;
}
static void OldFree(void)
{
    OldUndo();
    if (sOldPatch != NULL)
        Heap_Free(sOldPatch);
    sOldPatch = NULL;
    OldObjDone();
    if (sOldObj != NULL)
        Heap_Free(sOldObj);
    sOldObj = NULL;
    sOldBytes = 0;
}
static void TilePatches(BOOL undo)
{
    u32 i, n = sPatchCount, skip = 0, lastA = 0xFFFFFFFF, was = 0;
    u32 *k = sPatch;
    u16 *f = (u16 *)(k + n);
    const u16 *t = f + n;
    u16 *v = sPatchVal;
    BOOL fresh = sPatchNew;
    if (!undo && !sPatchNew)
    {
        // (every word still as the theme left it: nothing to do - this runs every vertical blank, before the game's own
        // copies)
        for (i = 0; i < n && *PW(k[i]) == v[i]; i++)
            ;
        if (i == n)
        {
            if (sPatchDead == 0)
                return;
            vu16 *b = PW(k[sPatchDead - 1]);     // (is there video memory again? one write and back tells)
            u16 w = *b;
            *b = w ^ 1;
            if (*b == w)
                return;
            *b = w;
        }
    }
    sPatchNew = FALSE;
    if (!undo)
        sPatchDead = 0;
    u32 tEnd = 0;                                // (undo: this tile's last patch + 1)
    BOOL tDrawn = FALSE;                         // (and whether the game has drawn another tile there)
    for (i = 0; i < n; i++)
    {
        vu16 *b = PW(k[i]);                      // (VRAM takes no byte writes)
        u32 a = PA(k[i]), w = *b, m, own;
        if (a != lastA)
        {
            lastA = a;
            was = w;                             // (the word as it was, before its patches - it may have two)
        }
        // (most of the tile's patched words are no longer as the theme left them: the game has drawn another tile, the others are only
        // equal by chance - the first dash of the Pokedex search's TYPE. Looked at while the page shows too: only the redrawn words
        // lost their mark there, the chance one stood alone at the undo)
        if (i >= tEnd)
        {
            s32 same = 0;
            for (tEnd = i; tEnd < n && PA(k[tEnd]) >> 4 == a >> 4; tEnd++)
                if (PO(k[tEnd]) != 0)
                    same += *PW(k[tEnd]) == v[tEnd] ? 1 : -1;
            tDrawn = same < 0;
        }
        own = v[i] == was && !tDrawn ? PO(k[i]) : 0;
        if (undo)
        {
            if (tDrawn)
                continue;
            // only the pixels the theme changed, in words still as it left them: the game may already have drawn the
            // next screen there, with pixels that happen to equal a patched one (that broke the next screen's maps,
            // and the field menu's icons after the bag: undone where they had never been patched)
            m = own & NibSame(w, t[i]);
            if (m != 0)
                *b = (u16)((w & ~m) | (f[i] & m));
            continue;
        }
        if (PSPARE(k[i]))
        {
            // (once, when the page comes up, or where the game has emptied it since; what was there comes back at the undo)
            if ((fresh || w == 0) && w != t[i])
            {
                f[i] = (u16)w;
                *b = (u16)(w = t[i]);
                own = 0xFFFF;
                if (*b != (u16)w)
                {
                    w = *b;
                    own = 0;
                    sPatchDead = i + 1;
                }
            }
            k[i] = PatchOwn(k[i], own);
            v[i] = (u16)w;
            continue;
        }
        // (from = to: a check, not a patch - the pixel must be that, else the patches of the 32x32 sprite that starts
        // there are left out: the field menu's registered item, another item has other pixels)
        // (in a battle's lower map: the whole cell must match, its unchanged digits too, for that cell alone - a pressed
        // button's cells share a digit with the idle one's, they were sent to other tiles: strips beside SHIFT)
        m = PM(k[i]) & NibSame(f[i], t[i]);
        // (and in the party menu's: the corner cell where SUMMARY meets the first card)
        BOOL cell = (a >= 0x100000 && a < 0x104000 && ((const u32 *)0x023C4000)[0] == 0x54504852
                     && ((const u32 *)0x023C4000)[1] == 0x31545854)
                    || (a >> 10 == 0x1F && sCurCfg == 0x70F5C34A);
        if (!cell && (m & ~NibSame(w, f[i])))
            skip = a + 256;
        if (a < skip)
            own = 0;
        else
        {
            m = PM(k[i]) & ~m & NibSame(w, f[i]);
            if (cell && (PM(k[i]) & ~NibSame(w, f[i])) != 0)
                m = 0;
            if (m != 0)
            {
                *b = (u16)(w = (w & ~m) | (t[i] & m));
                own |= m;
                if (*b != (u16)w)                // (no video memory there now, a screen closed: kept as it reads, tried again when
                {                                // there is some - in every blank the game's loading took 25 frames longer)
                    w = *b;
                    own = 0;
                    sPatchDead = i + 1;
                }
                u32 j;
                for (j = i; j-- > 0 && PA(k[j]) == a;)
                    v[j] = (u16)w;
            }
        }
        k[i] = PatchOwn(k[i], own);
        v[i] = (u16)w;
    }
}

// The new page's patches that the last one, still held, has too: carried over as they are, neither undone nor made again (the
// battle menu's buttons: 470 of 578 pixels are the same from one stage to the next)
static void PatchKeep(void)
{
    u32 i, j = 0, n = sPatchCount, o = sOldCount;
    const u16 *f = (const u16 *)(sPatch + n), *g = (const u16 *)(sOldPatch + o);
    for (i = 0; i < n && o != 0; i++)
    {
        u32 a = PA(sPatch[i]);
        while (j < o && PA(sOldPatch[j]) < a)
            j++;
        if (j == o)
            break;
        if ((sOldPatch[j] ^ sPatch[i]) << 6 == 0 && f[i] == g[j] && f[i + n] == g[j + o]
            && (j + 1 == o || PA(sOldPatch[j + 1]) != a) && (i + 1 == n || PA(sPatch[i + 1]) != a)
            && (j == 0 || PA(sOldPatch[j - 1]) != a))
        {
            sPatch[i] = sOldPatch[j];
            sPatchVal[i] = sOldVal[j];
            sOldPatch[j] = PatchOwn(sOldPatch[j], 0);
        }
    }
}

// Palette index patches: on a screen, colour c for palette RAM entry idx (0-1023: main BG, main OBJ, sub BG, sub
// OBJ), in palette RAM and the game's buffers for that palette (PaletteData ids 0 main BG, 1 sub BG, 2 main OBJ,
// 3 sub OBJ): what the owner's picture needs there that the palette files can't give (colours set by code, rows
// another screen loaded, colours under the hardware's dimming / blending, worked back). Set once when the screen
// shows, so fades still work on them.
static struct PgRow *sRows;  // the shown screen's row versions (pairs), kept: re-applied every frame, since the game
static u32 sRowN, sBloom, sRowFrames;   // may load the screen's palettes after its tile maps (= after the screen counts as shown)

static void ApplyRows(void)
{
    u32 i;
    if (sRows == NULL || sRowFrames == 0)      // (the first second of a screen: the late loads)
        return;
    sRowFrames--;
    // (after the first time only when the game loaded palettes since: every word of palette RAM and of all the game's
    // buffers each frame for a second cost the battle's intro 4 frames)
    if (!sPalDirty && sRowFrames != 59)
        return;
    sPalDirty = FALSE;
    if (sPalMode)
        sPalRows = 1;                          // (palette RAM: RegTask, in the vertical blank)
    else
        ReplaceRows((u32 *)0x05000000, (u32 *)0x05000800, sRows, sRowN, sBloom);   // palette RAM, both screens
    for (i = 0; i < PG_MAX_BUFS; i++)                                         // the game's palette buffers
        if (BufLive(i))
        {
            ReplaceRows(sBufs[i].unfaded, sBufs[i].unfaded + sBufs[i].size / 4, sRows, sRowN, sBloom);
            ReplaceRows(sBufs[i].faded, sBufs[i].faded + sBufs[i].size / 4, sRows, sRowN, sBloom);
        }
}

// the marked entries from the game's faded buffer (what its fades copy into palette RAM), then the row versions
static void PalCommit(void)
{
    u32 w, i;
    sPalCommit = 0;
#if RH_TEST && !RH_TIMERS
    gRhScreenSig.t[7] = *(vu16 *)0x04000006;    // VPROBE (PalCommit)
#endif
    for (i = 0; i < sPalListN; i++)
    {
        PAL[sPalList[i] >> 16] = (u16)sPalList[i];
        sPalAt[sPalList[i] >> 16] = 0;
    }
    sPalListN = 0;
    for (w = 0; w < 32; w++)
        if (sPalDiff[w] != 0)
        {
            // (the block's buffer looked up once: per colour it took 26 of the vertical blank's 71 lines, and the
            // game's maps and the tile patches after them came in while the top of the picture was drawn)
            u32 b, off = (w & 7) * 32, m = sPalDiff[w];
            const u16 *src = NULL;
            FOR_BUFS(b, w * 32)
                if ((off + 32) * 2 <= sBufs[b].size)
                {
                    src = (const u16 *)sBufs[b].faded + off;
                    break;
                }
            for (i = 0; m != 0; i++, m >>= 1)
                if (m & 1)
                    PAL[w * 32 + i] = src != NULL ? src[i] : (u16)GetBuf(w * 32 + i, TRUE);
            sPalDiff[w] = 0;
        }
    if (sPalRows)
    {
        sPalRows = 0;
        if (sRows != NULL)
            for (i = 0; i < 0x200; i += 8)      // (palette RAM's rows only, not every word: 8 times less to read)
                ReplaceRows((u32 *)0x05000000 + i, (u32 *)0x05000000 + i + 8, sRows, sRowN, sBloom);
    }
}

static u32 *sIndexUndo;     // (idx << 16 | colour it had) for the shown screen's index patches, then (idx << 16 |
                            // colour wanted): re-set every frame where the game's own colour came back (late loads),
                            // then the colour palette RAM showed
static u32 sIndexCount;
#define IDX_MARK 0x8000     // bit 15 (unused by the hardware) on the colours the index patches write
// an index patch's colour: its own, or (bit 31: a link) the colour another entry has now (palette RAM index in bits
// 0-9: e.g. each bag pocket's colour, from the pocket's palette row the game loads)
#define IdxWant(w) (((w) >> 31 ? PAL[(w) & 1023] & 0x7FFF : (w) & 0x7FFF) | IDX_MARK)
static u32 sFrame;                             // (vertical blanks counted by RegTask)
static u32 sHoldTick;               // (ThemeTask's runs)
static u32 IdxWantC(u32 i, u32 c);
static u32 *sRegs;         // register patches of the shown screen: (offset from 0x04000000 << 16 | value)
static u32 sRegCount;

// (an entry without a buffer: palette RAM, with the colour still waiting for the vertical blank)
static u32 GetIndex(u32 idx)
{
    u32 *p = PalPending(idx);
    return p != NULL && GetBuf(idx, FALSE) == PAL[idx] ? *p & 0xFFFF : GetBuf(idx, FALSE);
}

// index patch i's colour when the game's colour of the entry is c (with IDX_MARK: the theme's, so the one in the undo
// list). Bit 30 of a patch: the battle message box's small two-button icon, which the game blinks by giving its entries
// the box's own colour (entry 11 of the row): it goes the box's black then too
static u32 IdxWantC(u32 i, u32 c)
{
    u32 w = sIndexUndo[sIndexCount + i];
    if (w >> 30 == 1)
    {
        u32 e = w >> 16 & 15, box = GetIndex((w >> 16 & 1023) - e + 11);
        if (c == IDX_MARK)
            return IDX_MARK;            // (blinked off by the game with the box's colour as the theme has it: naming screen)
        if (c & IDX_MARK)
            c = sIndexUndo[i] & 0x7FFF;
        if (box & IDX_MARK)
            box = sIndexUndo[i - e + 11] & 0x7FFF;  // (entries 11, 12, 13 follow each other in the list)
        if (c == box)
            return IDX_MARK;
    }
    if (w >> 29 == 1)
    {
        // (bit 29: a panel behind the battle menu's buttons, half panel + three quarters of the background in Default:
        // the owner's colour on grass, elsewhere it follows the place's background the same way: entry 523, or where the
        // background's circle lies under it - bits 26, 27 - its 522 or 521; those are overlay sprites' colours)
        static u32 sAt = 0xFFFFFFFF;
        static s8 sByAll[3][3];
        u32 k, v = 0;
        const s8 *sBy = sByAll[w >> 26 & 3];
        if (sAt != sFrame)
        {
            static const u8 grass[3][3] = { { 14, 19, 11 }, { 13, 14, 10 }, { 11, 12, 10 } };
            u32 e;
            for (e = 0; e < 3; e++)
            {
                u32 g = GetIndex(523 - e);
                for (k = 0; k < 3; k++)
                    sByAll[e][k] = (s8)((3 * ((s32)(g >> (5 * k) & 31) - grass[e][k]) + 2) >> 2);
            }
            sAt = sFrame;
        }
        for (k = 0; k < 3; k++)
        {
            s32 q = (s32)(w >> (5 * k) & 31) + sBy[k];
            v |= (u32)(q < 0 ? 0 : q > 31 ? 31 : q) << (5 * k);
        }
        return v | IDX_MARK;
    }
    return IdxWant(w);
}


// SetIndex for a colour the game put back in its unfaded buffer (a reload): the faded copy and palette RAM only where no
// fade is under way for the entry (faded = the unfaded colour it had), else the fade goes on from the game's colours
// (the battle's exit fade: the message text would light up again)

// Whether an index patch waits (returns 2) or goes only into the game's unfaded buffer (1), not into the shown colours:
// 2 = the entry's row in the game's unfaded buffer is one colour (not 0: an empty row is a free one) - a fill, e.g. the
// battle intro's flash (the battle's screens are recognised from their tile maps before their palettes come); 1 = the
// row's faded copy is one colour while the unfaded isn't - the screen faded out (to black / white), its fade in still to
// come, which then brings the theme's colour (Default: the battle's lower screen stays black until it fades in)
// is the game fading the entry's row: most of its colours that aren't black differ from their unfaded copy (a row that is
// all black unfaded: the whole block's). An entry the game has black looks the same faded or not - the battle bag and
// party screens came up with the owner's colours of those entries at full brightness, two frames before their fade in
static BOOL RowFading(u32 b, u32 off)
{
    static u32 sKey, sWas;
    const u16 *un = (const u16 *)sBufs[b].unfaded, *fd = (const u16 *)sBufs[b].faded;
    u32 key = (sFrame << 12 | sHoldTick << 28) ^ (b << 5 | off >> 4 | 0x800), k, n = 0, d = 0, e = 0;
    if (key == sKey)
        return sWas;
    for (k = off & ~15u; k < (off | 15) + 1; k++)
        if ((k & 15) > 1 && (un[k] & 0x7FFF) != 0)
        {
            n++;
            d += (un[k] & 0x7FFF) != (fd[k] & 0x7FFF);
            e += (((fd[k] & 0x7FFF) + 1) & 0x7FFF) < 2;
        }
    if (n == 0)
        for (k = 0; k < sBufs[b].size / 2; k++)
            if ((k & 15) > 1 && (un[k] & 0x7FFF) != 0)
            {
                n++;
                d += (un[k] & 0x7FFF) != (fd[k] & 0x7FFF);
                e += (((fd[k] & 0x7FFF) + 1) & 0x7FFF) < 2;
            }
    sKey = key;
    // (one of the game's fades runs on this palette - its palette data's bits, from bit 2 one per palette - or the row stands black or
    // white for one to come. A row that only stays dimmed is not fading: the battle's message box behind the bag, the party)
    sWas = d * 2 > n && (e * 2 > n || (*(const u16 *)(sBufs[b].pd + 0x118) >> (2 + sBufs[b].id) & 1));
    return sWas;
}

// has the game loaded the entry's row (or, a row with nothing in it, the whole palette) into its buffers but not shown it
// yet: palette RAM still black where the faded copy isn't. The owner's colour then goes into the buffers only - the game
// brings it with its own (the battle bag's fade in: the owner's colours stood alone on black for two frames before it)
static BOOL PalWaits(u32 idx)
{
    static u32 sKey, sWas;
    u32 i, k, n = 0, off = idx & 255, key = (sFrame << 12 | sHoldTick << 28) ^ (idx >> 4 | 0x800);
    if (key == sKey)
        return sWas;
    sKey = key;
    sWas = FALSE;
    FOR_BUFS(i, idx)
        if (off * 2 < sBufs[i].size)
        {
            const u16 *fd = (const u16 *)sBufs[i].faded;
            u32 lo = off & ~15u, hi = lo + 16;
            for (;;)
            {
                for (k = lo; k < hi; k++)
                    if ((k & 15) > 1 && (fd[k] & 0x7FFF) != 0 && !(fd[k] & IDX_MARK))
                    {
                        n++;
                        if ((PAL[(idx & ~255u) + k] & 0x7FFF) != 0)
                            return FALSE;          // (shown)
                    }
                if (n != 0 || hi - lo > 16)
                    break;
                lo = 0;
                hi = sBufs[i].size / 2;
            }
            sWas = n != 0;
            break;
        }
    return sWas;
}
static void SetIndexWaits(u32 idx, u32 c)      // (the buffers only)
{
    u32 i, off = idx & 255;
    FOR_BUFS(i, idx)
        if (off * 2 < sBufs[i].size)
            ((u16 *)sBufs[i].unfaded)[off] = ((u16 *)sBufs[i].faded)[off] = (u16)c;
}

// The game emptied the entry's whole palette (all its own colours 0) after the page came up: a screen being left, black until the
// next one's palettes come. The page's colours stay out (the Pokedex search: its texts, then the next maps' tiles lit up on black)
static u8 sBlkSeen;                // (the blocks that had colours of the game's since the page came up, a bit each; bits 4-7: buffers)
static BOOL PalCleared(u32 idx)
{
    u32 i, k;
    FOR_BUFS(i, idx)
    {
        const u16 *un = (const u16 *)sBufs[i].unfaded;
        sBlkSeen |= 16 << (idx >> 8);
        for (k = 1; k < sBufs[i].size / 2; k++)
            if (un[k] != 0 && !(un[k] & IDX_MARK))
            {
                sBlkSeen |= 1 << (idx >> 8);
                return FALSE;
            }
        return sBlkSeen >> (idx >> 8) & 1;
    }
    return sBlkSeen >> (4 + (idx >> 8)) & 1;       // (its buffers gone: the game has closed the screen)
}

static BOOL IdxFading(u32 idx)
{
    u32 i, off = idx & 255;
    FOR_BUFS(i, idx)
        if (off * 2 < sBufs[i].size)
            return RowFading(i, off);
    return FALSE;
}

// an entry that is black now: is that the game's own (a screen closed, a fade, colours loaded but not shown yet)? The page's colour waits
static BOOL PalHeldBlack(u32 idx)
{
    return PalCleared(idx) || IdxFading(idx) || PalWaits(idx);
}

static void SetIndexKeepFade(u32 idx, u32 want, u32 old)
{
    u32 i, off = idx & 255, found = 0;
    FOR_BUFS(i, idx)
        if (off * 2 < sBufs[i].size)
        {
            u16 *fd = (u16 *)sBufs[i].faded;
            BOOL fade = (old & 0x7FFF) == 0 && RowFading(i, off);
            ((u16 *)sBufs[i].unfaded)[off] = (u16)want;
            if (((fd[off] ^ old) & 0x7FFF) == 0 && !fade)        // (a fade in brings the theme's colour without its mark)
            {
                fd[off] = (u16)want;
                PalW(idx, want);
            }
            found = 1;
        }
    if (!found)
        PalW(idx, want);
}

static BOOL FadedRowBlack(u32 idx)
{
    u32 i, k, n = 0, r0 = idx & 0xF0;
    FOR_BUFS(i, idx)
        if ((r0 + 16) * 2 <= sBufs[i].size)
        {
            const u16 *fd = (const u16 *)sBufs[i].faded;
            for (k = 2; k < 16; k++)
                if (fd[r0 + k] & IDX_MARK)         // (the theme's: the last page's, put on this row as the game loaded it)
                    continue;
                else if (fd[r0 + k] != 0)
                    return FALSE;
                else
                    n++;
            return n != 0;
        }
    return FALSE;
}

#define GF_ExpHeap_FndGetTotalFreeSize ((u32 (*)(u32))(0x0201ABEC | 1))
// what no page can do without, the screen list and the open file: from the 20 KB kept for the game if need be (it was measured to
// need under 100 bytes there). 64 bytes short of them, a battle's first screens left the whole theme without its pages
static void *NeedAlloc(u32 size)
{
    void *p = SafeAlloc(size);
    if (p == NULL && GF_ExpHeap_FndGetTotalFreeSize(0) >= size + 0x2000)
        p = Heap_AllocAtEnd(0, size);
    return p;
}

static u32 *sSigs;         // the file's screen list (fingerprint, offset) pairs, read once (system heap)
static u32 sSigCount, sRowsAt, sFuzzyAt;

// The screen list's entry for a fingerprint: the offset of its page, 0 (none), or bit 31 + a palette RAM index: the
// screen comes in versions told apart by that entry's colour (the bag's pockets, a pressed button: the same tile
// maps), each with a page of its own under the fingerprint mixed with the colour (tools/rh/amoled/learn.py)
static u32 FindPage(u32 sig)
{
    u32 file[FSFILE_SIZE / 4], hdr[4], lo, hi, mid;
    if (sSigs == NULL)
    {
        FS_InitFile(file);
        if (!FS_OpenFile(file, "data/rh_amoled_pages.bin"))
            return 0;
        if (FS_ReadFile(file, hdr, 16) == 16 && hdr[0] == PG_MAGIC && hdr[1] != 0)
        {
            sSigs = NeedAlloc(hdr[1] * 8);
            if (sSigs == NULL)
            {
                FS_CloseFile(file);
                return 0;          // (no room now: try again on the next screen)
            }
            FS_ReadFile(file, sSigs, hdr[1] * 8);
            sSigCount = hdr[1];
            sRowsAt = 16 + hdr[1] * 8;
            sFuzzyAt = hdr[3];
        }
        FS_CloseFile(file);
        if (sSigs == NULL)
        {
            sSigs = (u32 *)1;      // (no list in the ROM: never look again)
            sSigCount = 0;
        }
    }
    lo = 0; hi = sSigCount;
    while (lo < hi)
    {
        mid = (lo + hi) / 2;
        if (sSigs[mid * 2] == sig)
            return sSigs[mid * 2 + 1];
        if (sSigs[mid * 2] < sig)
            lo = mid + 1;
        else
            hi = mid;
    }
    return 0;
}

static u32 *sPgFile;        // the pages file, open
static u32 *PgFile(void)
{
    if (sPgFile == NULL)                       // (opened once, kept open: opening by path costs a directory search,
    {                                          // and a new screen's colours should be in before the frame is drawn)
        if ((sPgFile = NeedAlloc(FSFILE_SIZE)) == NULL)
            return NULL;
        FS_InitFile(sPgFile);
        if (!FS_OpenFile(sPgFile, "data/rh_amoled_pages.bin"))
        {
            Heap_Free(sPgFile);
            sPgFile = NULL;
        }
    }
    return sPgFile;
}

// A screen whose exact fingerprint has no page (the owner's screen in another state: a 4th move, more items in the
// bag, another Pokemon...): the learned screen with the same layer setup whose map regions match best (at least 3 of
// 4 of the regions either shows something in, and no other as good). Its page then goes on, tile patches too (they
// are on the screen's ROM graphics only, at the same place in every state of it, and check each pixel first). The list (tools/rh/gen_rh_amoled.py): { u32 count, count x { u32 fingerprint,
// u32 layer setup, u16 regions[48] } }, read once.
#define FZ_EMPTY 0x9070            // a region without tiles
#define FZ_SIZE  (8 + 96)
#define FZ_CACHE 16                // results kept: a screen's animated maps give fingerprints that come back
static u32 sFzSig[FZ_CACHE], sFzRes[FZ_CACHE], sFzNext;
static u8 *sFzTable;
#define FZ_CFGS 40
struct FzDir { u32 cfg; u16 at, n; };           // (a layer setup of learned screens: its entries in the file)
static struct FzDir sFzDir[FZ_CFGS];
static u32 sFzCfgs;                             // (0: not read yet)
static u32 sFzTabCfg, sFzTabN;                  // (the setup whose entries sFzTable has)
static u32 sFzTot;              // (the regions the best one was compared in)
static BOOL sFzGood;             // (the last FuzzyFind: 5 of 6 regions the same)
static u32 FuzzyScore(const u8 *e, u32 *best, u32 *bm, u32 *tie)
{
    const u16 *r = (const u16 *)(e + 8);
    u32 i, tot = 0, m = 0, x = 64;
    if (*(const u32 *)(e + 4) != sCurCfg)
        return 0;
    for (i = 0; i < 48; i++)
    {
        if ((r[i] == FZ_EMPTY || r[i] == 0) && (sCurReg[i] == FZ_EMPTY || sCurReg[i] == 0))
            continue;
        tot++;
        // (the same cells, wherever their tiles are - the bag's texts sit elsewhere after an item was looked at -; as
        // good as another screen: the one with the tiles in the same place, FIGHT and FIGHT pressed)
        m += ((r[i] ^ sCurReg[i]) & 0x0FFF) == 0;
        x += r[i] == sCurReg[i];
        // (a part of the learned screen that is not here counts against it: talking, the menu's own page and not the
        // open menu's, which has an info strip on the upper screen)
        x -= ((r[i] ^ sCurReg[i]) & 0x0FFF) != 0 && r[i] != FZ_EMPTY && r[i] != 0;
    }
    if (tot == 0 || m * 4 < tot * 3)
        return 0;
    m = m << 8 | x;
    if (m > *bm)
    {
        *bm = m; *best = *(const u32 *)e; *tie = 0; sFzTot = tot;
    }
    else if (m == *bm && *(const u32 *)e != *best)
        *tie = 1;                      // (states of one family leading to the same screen: no tie)
    return 0;
}

// A battle's lower screen with one button pressed: the same layers, at most two of the regions of their maps differ from what
// they were when the page came up - the page stays (its colours went for the length of the press: the summary's stat labels
// turned white, the SHIFT button lost its outline)
static u32 sPgShown, sObjCopyCount;
static u32 sShownCfg;
static u16 sShownReg[48];
static BOOL SamePressed(void)
{
    u32 i, d = 0;
    if (sPgShown == 0 || sShownCfg != sCurCfg || sObjCopyCount >= 8
        || ((const u32 *)0x023C4000)[0] != 0x54504852 || ((const u32 *)0x023C4000)[1] != 0x31545854)
        return FALSE;
    for (i = 0; i < 48; i++)
        d += sShownReg[i] != sCurReg[i];
    return d <= 2;
}

static u32 sFzGoods;            // (sFzGood of the results kept, a bit each; the upper half: all regions the same)
static BOOL sFzAll;
static BOOL sFzClose;            // (5 of 6 regions, whatever the other pages)
static u32 sFzCloses, sLastCfg, sKeepAt;
// the last FuzzyFind's page is far ahead of all others: a quarter of the regions more than any (the same screen with other
// texts, moves or Pokemon - its texts in the game's other text buffer had 20 of 26 regions, the next page 10)
static BOOL FuzzyAhead(u32 best, u32 m)
{
    u32 k, i;
    for (k = 0; k < sFzTabN; k++)
    {
        const u8 *e = sFzTable + k * FZ_SIZE;
        const u16 *q = (const u16 *)(e + 8);
        u32 o = 0;
        if (*(const u32 *)e == best)
            continue;
        for (i = 0; i < 48; i++)
            o += !((q[i] == FZ_EMPTY || q[i] == 0) && (sCurReg[i] == FZ_EMPTY || sCurReg[i] == 0))
                 && ((q[i] ^ sCurReg[i]) & 0x0FFF) == 0;
        if ((o * 4) + sFzTot > m * 4)
            return FALSE;
    }
    return TRUE;
}
static BOOL sPressed;            // (the lower screen is the shown one with a button pressed)
static u32 FuzzyFind(u32 sig)
{
    u32 k, n = 0, best = 0, bm = 0, tie = 0, *file;
    for (k = 0; k < FZ_CACHE; k++)
        if (sFzSig[k] == sig && sig != 0)
        {
            sFzGood = sFzGoods >> k & 1;
            sFzAll = sFzGoods >> (k + 16) & 1;
            sFzClose = sFzCloses >> k & 1;
            return sFzRes[k];
        }
    sFzGood = sFzAll = sFzClose = FALSE;
    if (sFuzzyAt == 0)
        return 0;
    if (sFzTable == NULL || sFzTabCfg != sCurCfg)
    {
        // (only the entries of the layer setup on screen, kept in memory: all of them are 11 KB, a battle never had the room,
        // and read from the card for every fingerprint they came too late for a screen's first frame. No room even so: once
        // the screen holds still, a few at a time from the card)
        static u32 sRetry, sWait;
        u32 buf[FZ_SIZE / 4 * 4], at, c, size, room;
        if (sFzCfgs != 0)
        {
            for (k = 0; k < sFzCfgs && sFzDir[k].cfg != sCurCfg; k++)
                ;
            if (k == sFzCfgs)
                return 0;                       // (nothing for a layer setup no learned screen has)
            // (put off the first time, a pressed battle button lost the menu's page for as long as the game was loading;
            // not on a battle's Pokemon and bag screens: nothing moves there)
            size = sFzDir[k].n * FZ_SIZE;
            room = GF_ExpHeap_FndGetTotalFreeSize(0) + (sFzTable != NULL ? sFzTabN * FZ_SIZE : 0);
            if (room < size + 0x2C00 && sRetry != 0 && sFrame - sRetry < 20 && sig != sWait && !sPressed
                && !(sHpReady && *(vu16 *)0x0400100C == 0x010A))
            {
                sWait = sig;
                return 0;
            }
        }
        sWait = sig;
        sRetry = sFrame | 1;
        if (sFzTable != NULL)
            Heap_Free(sFzTable);
        sFzTable = NULL;
        if ((file = PgFile()) == NULL)
            return 0;
        FS_SeekFile(file, sFuzzyAt, 0);
        if (FS_ReadFile(file, &n, 4) != 4 || n == 0 || n > FZ_CFGS)
            return 0;
        if (sFzCfgs == 0)
        {
            FS_ReadFile(file, sFzDir, n * sizeof(struct FzDir));
            sFzCfgs = n;
        }
        for (k = 0; k < sFzCfgs && sFzDir[k].cfg != sCurCfg; k++)
            ;
        if (k == sFzCfgs)
            return 0;
        n = sFzDir[k].n;
        FS_SeekFile(file, sFuzzyAt + 4 + sFzCfgs * sizeof(struct FzDir) + sFzDir[k].at * FZ_SIZE, 0);
        if (GF_ExpHeap_FndGetTotalFreeSize(0) >= n * FZ_SIZE + 0x2C00
            && (sFzTable = Heap_AllocAtEnd(0, n * FZ_SIZE)) != NULL)
        {
            FS_ReadFile(file, sFzTable, n * FZ_SIZE);
            sFzTabCfg = sCurCfg;
            sFzTabN = n;
        }
        for (at = 0; at < n && sFzTable == NULL; at += c)
        {
            c = n - at < 4 ? n - at : 4;
            FS_ReadFile(file, buf, c * FZ_SIZE);
            for (k = 0; k < c; k++)
                FuzzyScore((const u8 *)buf + k * FZ_SIZE, &best, &bm, &tie);
        }
    }
    if (sFzTable != NULL)
        for (k = 0; k < sFzTabN; k++)
            FuzzyScore(sFzTable + k * FZ_SIZE, &best, &bm, &tie);
    k = sFzNext++ % FZ_CACHE;
    sFzSig[k] = sig;
    sFzRes[k] = tie ? 0 : best;
    sFzGood = sFzRes[k] != 0 && ((bm >> 8) * 6 >= sFzTot * 5 || (sFzTable != NULL && FuzzyAhead(best, bm >> 8)));
    sFzAll = sFzGood && bm >> 8 == sFzTot;
    sFzClose = sFzRes[k] != 0 && (bm >> 8) * 6 >= sFzTot * 5;
    sFzCloses = (sFzCloses & ~(1u << k)) | (u32)sFzClose << k;
    sFzGoods = (sFzGoods & ~(0x10001u << k)) | (u32)sFzGood << k | (u32)sFzAll << (k + 16);
    return sFzRes[k];
}

// Row rules (tools/rh/amoled/learn.py): buttons with a palette row each, the selected one told apart by the game's
// colours (the field menu's cursor). Every frame each row of the rule: the game shows it unselected (its key entry has
// the unselected colour) -> the owner's colours (what the game had is kept); the game changed it (selected) -> the
// game's colours back where the owner's still are. The theme's colours carry IDX_MARK (bit 15), the game's don't.
struct RowRule { u32 w[2]; u16 col[16]; u16 save[256]; };
static struct RowRule *sRules;
static u32 sRuleCount;
static void RowRules(BOOL undo)
{
    // (two passes: first every rule puts back what it replaced where its colours no longer belong, then the rules set
    // theirs. A saved colour carries IDX_MARK: 0 = this rule replaced nothing there. Several rules may share a row - a
    // page's rules for a chosen and an unchosen button - and one put 0 over another's colours: the menu's outlines black)
    u32 n, j, e, k, pass;
    for (pass = 0; pass < (undo ? 1 : 2); pass++)
        for (n = 0; n < sRuleCount; n++)
        {
            struct RowRule *r = &sRules[n];
            u32 blk = r->w[0] >> 16 & 3, key = r->w[0] >> 24 & 15, kc = r->w[1] & 0x7FFF, em = r->w[1] >> 16;
            for (j = 0; j < 16; j++)
            {
                u32 base = blk * 256 + j * 16, kv;
                BOOL on;
                if (!(r->w[0] >> j & 1))
                    continue;
                kv = GetIndex(base + key);
                if (!undo && (kv & IDX_MARK))
                    continue;                       // (ours still: unselected)
                on = !undo && (kv & 0x7FFF) == kc;
                if (on != (BOOL)pass)
                    continue;
                for (e = 0, k = 0; e < 16; e++)
                {
                    u32 c;
                    u16 *sv = &r->save[j * 16 + e];
                    if (!(em >> e & 1))
                        continue;
                    c = GetIndex(base + e);
                    if (!on)
                    {
                        if ((c & IDX_MARK) && (*sv & IDX_MARK))
                            SetIndex(base + e, *sv & 0x7FFF);
                        *sv = 0;
                    }
                    else if (c != (r->col[k] | IDX_MARK))
                    {
                        if (!(c & IDX_MARK) || !(*sv & IDX_MARK))
                            *sv = (u16)(c | IDX_MARK);
                        SetIndex(base + e, r->col[k] | IDX_MARK);
                    }
                    k++;
                }
            }
        }
}

static u32 sMenuRed;                // (the field menu's button the game has just marked, + 1: MenuRed)
static u16 sMenuRow[2];             // (its red: entries 2 and 9 of its row)
static u32 sMenuDim;                // (MenuOpens has the others dimmed)
static u32 sPenFrame;               // (the last vertical blank with the pen on the touch screen)
// the page after MenuOpens: the colours it wrote over that no undo list has (as loaded: the page's rules read them) - all pending,
// the page's own come in the same vertical blank
static void MenuOpensUndo(void)
{
    u32 k;
    for (k = 0; k < 7 && sMenuDim != 0; k++)
        if (k != sMenuDim - 1 && GetIndex(770 + k * 16) == 0x8421)
        {
            PalW(770 + k * 16, 0x0842);
            PalW(777 + k * 16, 0x1D81);
        }
    if (sMenuDim != 0 && PAL[225] == 0x0421)
        PalW(225, 0x2D6B);
    sMenuDim = 0;
}

static BOOL sFuzzyShown, sFuzzyNext;    // the shown (next) page was found by FuzzyFind
struct ObjCopy { u32 w[2], mine; };   // (ObjCopies, below; mine: the copy's place was found empty, it is the theme's)
static struct ObjCopy *sObjCopies;
static u32 sObjEngMask;          // (bit per engine some entry is for)
static u16 sObjAct[64];          // (the entries the sprite pass acts on: ObjCopies)
static u32 sObjActCount;
static u32 sActPal[2];           // (the palette rows the sprite pass's entries act on, per engine)
static u16 sObjOv[128];          // (the overlay sprites: by slot in the game's copies - sSlotOwn - all in RegTask's pass)
static u32 sObjOvCount;
static u16 sObjKey[64];          // (those matched by their sprite's tile, and the tiles: ObjCopies)
static u32 sObjKeyCount, sObjTileMask[32];
static u32 sObjCopyCount;
static void ObjCopyTiles(void);
static void ObjCopies(u32 offset, u32 size, u16 *obuf);
static u32 sRuleCalls;
static u32 sObjDone, sRuleFrame = 0xFFFFFFFF, sTilesFrame = 0xFFFFFFFF, sHookFrame = 0xFFFFFFFF, sHooked;       // (vertical blanks counted by RegTask; the frame ObjCopies last ran in)
// a page's memory: when the system heap has no room (its 20 KB for the game kept), the fuzzy table (FuzzyFind: ~5 KB,
// read again later when there is room) goes first - the battle's command menu lost its tile patches by ~1 KB
// the last pages' bytes, kept while the system heap has room to spare (moving between the same screens - the overworld,
// the field menu, the bag, the battle's menus - read the same pages from the card again on every switch)
#define PG_CACHE 2
static u8 *sPgCache[PG_CACHE];
static u32 sPgCacheAt[PG_CACHE], sPgCacheLen[PG_CACHE], sPgCacheNext;
static u8 *sPgBuf;
static u32 sPgTemp;          // (the page's bytes are in a buffer only for the moment, this long: not counted by PageAlloc)
static void PgCacheDrop(void)
{
    u32 k;
    for (k = 0; k < PG_CACHE; k++)
        if (sPgCache[k] != NULL && sPgCache[k] != sPgBuf)
        {
            Heap_Free(sPgCache[k]);
            sPgCache[k] = NULL;
        }
}
static void *PageAlloc(u32 size)
{
    // (memory given back before the game runs on - the page's buffer, the last screen's held patches - counts as free)
    void *p = sPgTemp + sOldBytes == 0 ? SafeAlloc(size)
              : GF_ExpHeap_FndGetTotalFreeSize(0) + sPgTemp + sOldBytes >= size + 0x5000 && GF_ExpHeap_FndGetTotalFreeSize(0) >= size + 0x1000
              ? Heap_AllocAtEnd(0, size) : NULL;
    if (p == NULL)                     // (the kept pages first)
    {
        PgCacheDrop();
        p = SafeAlloc(size);
    }
    // (last: 6 of the 20 KB kept for the game, which itself was measured to need under 100 bytes there - a page's part
    // that finds no room is left out, Oak's Touch label lost its box by some 100 bytes)
    if (p == NULL && GF_ExpHeap_FndGetTotalFreeSize(0) + sPgTemp + sOldBytes >= size + 0x1800
        && GF_ExpHeap_FndGetTotalFreeSize(0) >= size + 0x1000)
        p = Heap_AllocAtEnd(0, size);
    if (p == NULL && sFzTable != NULL)
    {
        Heap_Free(sFzTable);
        sFzTable = NULL;
        return PageAlloc(size);
    }
    // (then what is held of the last screen until the new one shows: its sprites, its patches - one frame of it half gone,
    // not a part of the new page missing for good)
    if (p == NULL && (sOldPatch != NULL || sOldObj != NULL))
    {
        OldFree();
        return PageAlloc(size);
    }
#if RH_TEST && !RH_TIMERS
    if (p == NULL)
        gRhScreenSig.t[8] += 1 + (size << 8);          // VPROBE (test tools: page parts left out, and their bytes)
#endif
    return p;
}

// The page's bytes read in one go when the system heap has room for them and the page's own memory (a card read per
// item - about ten - made a page come too late for one-frame states: the bag pocket's press): PgSeek / PgRead from
// memory while inside them, else from the card. Its end: the next page's start (pages follow in fingerprint order)
static u32 sPgShown;         // (the shown screen's page: its place in the file, 0 none)
static u32 sPgBase, sPgLen, sPgPos;
static void PgLoad(u32 *file, u32 at)
{
    u32 k, end = sFuzzyAt, len;
    for (k = 0; k < sSigCount; k++)
        if (!(sSigs[k * 2 + 1] >> 31) && sSigs[k * 2 + 1] > at && sSigs[k * 2 + 1] < end)
            end = sSigs[k * 2 + 1];
    sPgBuf = NULL;
    sPgPos = at;
    len = end - at;
    for (k = 0; k < PG_CACHE; k++)
        if (sPgCache[k] != NULL && sPgCacheAt[k] == at && sPgCacheLen[k] == len)
        {
            sPgBuf = sPgCache[k];
            sPgBase = at;
            sPgLen = len;
            return;
        }
    if (end <= at || len > 0x2000)
        return;
    if (GF_ExpHeap_FndGetTotalFreeSize(0) >= 2 * len + 0x5800)
        sPgBuf = SafeAlloc(len);
    else if (GF_ExpHeap_FndGetTotalFreeSize(0) + sOldBytes >= len + 0x4000 && GF_ExpHeap_FndGetTotalFreeSize(0) >= len + 0x1000)
    {
        // (little room, in a battle: a buffer just while the page goes in - given back before the game runs on, so out
        // of its own 20 KB for once; the item list's page took 160 scanlines in 8 reads, its text came a frame late)
        sPgBuf = Heap_Alloc(0, len);
        sPgTemp = sPgBuf != NULL ? len : 0;
    }
    if (sPgBuf == NULL)
        return;
    FS_SeekFile(file, at, 0);
    if ((u32)FS_ReadFile(file, sPgBuf, len) != len)
    {
        Heap_Free(sPgBuf);
        sPgBuf = NULL;
        sPgTemp = 0;
        return;
    }
    sPgBase = at;
    sPgLen = len;
}
static void PgSeek(u32 *file, s32 off, u32 whence)
{
    sPgPos = whence == 1 ? sPgPos + off : (u32)off;
    if (sPgBuf == NULL || sPgPos < sPgBase || sPgPos > sPgBase + sPgLen)
        FS_SeekFile(file, (s32)sPgPos, 0);
}
static s32 PgRead(u32 *file, void *dst, s32 n)
{
    if (sPgBuf != NULL && sPgPos >= sPgBase && sPgPos + (u32)n <= sPgBase + sPgLen)
    {
        vu8 *d = dst;                            // (volatile: no library memcpy call - the blob has none)
        const u8 *src = sPgBuf + (sPgPos - sPgBase);
        s32 k;
        if ((((u32)d | (u32)src | (u32)n) & 3) == 0)
            for (k = 0; k < n; k += 4)
                *(vu32 *)(d + k) = *(const u32 *)(src + k);
        else
            for (k = 0; k < n; k++)
                d[k] = src[k];
        sPgPos += (u32)n;
        return n;
    }
    FS_SeekFile(file, (s32)sPgPos, 0);
    n = FS_ReadFile(file, dst, n);
    if (n > 0)
        sPgPos += (u32)n;
    return n;
}

static void ShowScreen(u32 sig)
{
    u32 *file, hdr[3], ent[2], mid, n = 0, i, bloom = 0, pair[2];
    struct PgRow *row;
    ent[1] = FindPage(sig);
    sPgShown = 0;
    if (ent[1] == 0 || ent[1] >> 31)
        return;
    sPgShown = ent[1];
    gRhScreenSig.shown = sig;
    if ((file = PgFile()) == NULL)
        return;
    PgLoad(file, ent[1]);
    PgSeek(file, ent[1], 0);
    PgRead(file, &n, 4);
    mid = n;                         // (the real count, for the tile patches' offset)
    hdr[1] = (sRowsAt - 16) / 8;
    // its tile patches: after the pairs
    PgSeek(file, ent[1] + 4 + mid * 8, 0);
    n = 0;
    if (PgRead(file, &n, 4) == 4 && n != 0 && n <= 8192)
    {
        // (the index patches' memory first: small, and without them the whole screen is wrong - the Pokedex's search
        // results had room for their many tile patches only and stayed white)
        i = 0;
        PgSeek(file, ent[1] + 4 + mid * 8 + 4 + n * 8, 0);
        if (PgRead(file, &i, 4) == 4 && i != 0 && i <= 1024)
            sIndexUndo = PageAlloc(i * 12);
        PgSeek(file, ent[1] + 4 + mid * 8 + 4, 0);
        sPatch = PageAlloc(n * PATCH_BYTES);
        if (sPatch != NULL)
        {
            PgRead(file, sPatch, n * 8);
            sPatchVal = (u16 *)(sPatch + n) + 2 * n;
            sPatchNew = TRUE;
            sPatchCount = n;
            PatchKeep();
        }
    }
    // its palette index patches: after the tile patches (what each entry had is kept, to undo them)
    PgSeek(file, ent[1] + 4 + mid * 8 + 4 + n * 8, 0);
    pair[1] = ent[1] + 4 + mid * 8 + 4 + n * 8;
    if (PgRead(file, &n, 4) == 4 && n != 0 && n <= 1024)
    {
        if (sIndexUndo == NULL)
            sIndexUndo = PageAlloc(n * 12);
        if (sIndexUndo != NULL)
        {
            PgRead(file, sIndexUndo + n, n * 4);
            sIndexCount = n;                    // (for IdxWantC)
            for (i = 0; i < n; i++)
            {
                pair[0] = sIndexUndo[n + i];
                // (palette RAM gets the buffer's colour back too: palette RAM may not have it yet, the game's copy
                // into it still to come; a later load straight into palette RAM is seen in ThemeTask)
                sIndexUndo[i] = (pair[0] & 0x3FF0000) | (GetIndex(pair[0] >> 16 & 1023) & 0x7FFF);
                sIndexUndo[2 * n + i] = sIndexUndo[i] & 0x7FFF;
                // (palette RAM only for now: the row versions below find their rows in the game's buffers; not over a
                // fade under way - the faded copy not the unfaded colour - or the screen flashed bright as it faded)
                if (!sPalMode)                  // (a screen change: the index patches below, in the blank)
                    PAL[pair[0] >> 16 & 1023] = (u16)IdxWantC(i, sIndexUndo[i] & 0x7FFF);
            }
        }
        sIndexCount = sIndexUndo != NULL ? n : 0;
    }
    else if (n > 1024)
        n = 0;
    // its register patches: after the index patches
    pair[1] += 4 + n * 4;
    PgSeek(file, pair[1], 0);
    if (PgRead(file, &n, 4) != 4 || n > 16)
        n = 0;
    if (n != 0)
    {
        sRegs = PageAlloc(n * 4);
        if (sRegs != NULL)
        {
            PgRead(file, sRegs, n * 4);
            sRegCount = n;
        }
    }
    // its row rules: after the register patches; then its sprite copies (read in order: the rules' size varies)
    PgSeek(file, pair[1] + 4 + n * 4, 0);
    i = PgRead(file, &n, 4) == 4 && n <= 4;
    if (i && n != 0 && (sRules = PageAlloc(n * sizeof(struct RowRule))) == NULL)
        i = FALSE;
    pair[0] = i;                       // (the file is at the sprite copies)
    if (i && n != 0)
    {
        for (i = 0; i < n; i++)
        {
            struct RowRule *r = &sRules[i];
            u32 k, c = 0;
            PgRead(file, r->w, 8);
            for (k = 0; k < 16; k++)
                c += r->w[1] >> (16 + k) & 1;
            PgRead(file, r->col, (c + (c & 1)) * 2);
            for (k = 0; k < 256; k++)
                r->save[k] = 0;
        }
        sRuleCount = n;
    }
    bloom = 0xFFFFFFFF;                  // (the file's place after the sprite copies: the rows inline; unknown)
    if (pair[0] && PgRead(file, &n, 4) == 4)
        bloom = n;
    if (bloom != 0xFFFFFFFF && n != 0 && n <= 512  // (512: pixel patches, overlay tiles: ObjCopyTiles)
        && (sObjCopies = PageAlloc(n * sizeof(struct ObjCopy))) != NULL)
    {
        // (one read for all: a read per entry - ~100 with pixel patches - cost frames when the screen came up)
        PgRead(file, sObjCopies, n * 8);
        for (i = n; i-- > 0;)                    // (spread out to 12-byte entries, from the end: no overlap)
        {
            u32 a = ((u32 *)sObjCopies)[2 * i], b = ((u32 *)sObjCopies)[2 * i + 1];
            sObjCopies[i].w[0] = a;
            sObjCopies[i].w[1] = b;
            sObjCopies[i].mine = 0;
        }
        sObjCopyCount = n;
        for (i = 0; i < 32; i++)
            sObjTileMask[i] = 0;
        for (i = 0, sObjEngMask = 0, sObjActCount = 0, sObjKeyCount = 0, sObjOvCount = 0, sActPal[0] = sActPal[1] = 0; i < n; i++)
        {
            u32 w0 = sObjCopies[i].w[0];
            sObjEngMask |= 1u << (w0 & 1);
            // (the entries the sprite pass acts on: not pixel patches, tile words or scanline colours; those matched by
            // their sprite's tile - palette moves of one tile, tile copies - apart: a slot is looked at only when its
            // tile is one of theirs)
            if ((w0 >> 12 & 1) || (w0 >> 15 & 1) || ((w0 >> 13 & 1) && !(w0 >> 14 & 1)))
                continue;
            if (!(w0 >> 14 & 1) && !(w0 >> 9 & 1) && !(w0 >> 11 & 1) && sObjKeyCount < 64)
            {
                sObjKey[sObjKeyCount++] = (u16)i;
                sObjTileMask[(w0 >> 16 & 1023) >> 5] |= 1u << (w0 >> 16 & 31);
            }
            else if (w0 >> 14 & 1)
            {
                if (sObjOvCount < 128)
                    sObjOv[sObjOvCount++] = (u16)i;
            }
            else if (sObjActCount < 64)
            {
                sObjAct[sObjActCount++] = (u16)i;
                sActPal[w0 & 1] |= 1u << (w0 >> 4 & 15);
            }
        }
    }
    // its row versions last (many reads: the index patches above are in palette RAM before the vertical blank ends,
    // a new screen has the owner's colours from its first frame), then the index patches again on top of them
    n = mid > PG_MAX / 2 ? PG_MAX / 2 : mid;
    row = n ? PageAlloc(sizeof(struct PgRow) * n * 2) : NULL;
    if (row != NULL)
    {
        // each patch: the row it finds (any version) and the version it writes, as two list items; the rows are
        // inline after the sprite copies (one read: a seek and read per row cost frames when the screen came up)
        u32 at = bloom;
        bloom = 0;
        if (at != 0xFFFFFFFF)
        {
            if (sObjCopies == NULL)
                PgSeek(file, at * 8, 1);    // (sprite copies not kept: past them)
            // (all the pairs' rows in one read, through the rows' own memory from the end: 64 bytes each into 72-byte
            // items, spread out from the last one - no overlap)
            if (PgRead(file, row, n * 64) == (s32)(n * 64))
                for (i = n; i-- > 0;)
                {
                    vu32 *src = (vu32 *)row + i * 16;    // (volatile: no library memmove call - the blob has none)
                    u32 k;
                    vu32 tmp[16];
                    for (k = 0; k < 16; k++)
                        tmp[k] = src[k];
                    for (k = 0; k < 8; k++)
                    {
                        row[2 * i].c[k] = tmp[k];
                        row[2 * i + 1].c[k] = tmp[8 + k];
                    }
                }
        }
        for (i = 0; i < n; i++)
        {
            if (at == 0xFFFFFFFF)                // (the old way: the pair's row numbers, the rows from the list)
            {
                PgSeek(file, ent[1] + 4 + i * 8, 0);
                PgRead(file, pair, 8);
                PgSeek(file, 16 + hdr[1] * 8 + pair[0] * 32, 0);
                PgRead(file, row[2 * i].c, 32);
                PgSeek(file, 16 + hdr[1] * 8 + pair[1] * 32, 0);
                PgRead(file, row[2 * i + 1].c, 32);
            }
            row[2 * i].target = 2 * i + 1;
            row[2 * i + 1].target = 2 * i + 1;
            bloom |= 1u << (row[2 * i].c[0] & 31);
        }
        sRows = row; sRowN = n * 2; sBloom = bloom; sRowFrames = 60;
        ApplyRows();
    }
    for (i = 0; i < sIndexCount; i++)
    {
        // (all the game's copies when no fade is under way; else the unfaded colour only, the fade carries it)
        u32 idx = sIndexUndo[sIndexCount + i] >> 16 & 1023;
        // (a row the game holds black - its faded copy all 0 but entry 1, which may cycle - waits for the fade in:
        // the battle intro's lower screen showed before it)
        // (and any row a fade is under way on: the Pokedex's search screen flashed at full brightness for a frame)
        if (FadedRowBlack(idx) || IdxFading(idx))
            SetIndexKeepFade(idx, IdxWantC(i, GetIndex(idx)), GetIndex(idx));
        else if (PalWaits(idx))
            SetIndexWaits(idx, IdxWantC(i, GetIndex(idx)));
        else
            SetIndex(idx, IdxWantC(i, GetIndex(idx)));
    }

    if (sPgBuf != NULL)
    {
        u32 k, kept = 0;
        for (k = 0; k < PG_CACHE; k++)
            kept |= sPgCache[k] == sPgBuf;
        // (kept for the next visit while 28 KB stay free - the game's 20 and room for a page; a page that finds no
        // room drops the kept ones first, PageAlloc)
        if (!kept && sPgTemp == 0 && GF_ExpHeap_FndGetTotalFreeSize(0) > 0x7000)
        {
            k = sPgCacheNext++ % PG_CACHE;
            if (sPgCache[k] != NULL)
                Heap_Free(sPgCache[k]);
            sPgCache[k] = sPgBuf;
            sPgCacheAt[k] = sPgBase;
            sPgCacheLen[k] = sPgLen;
        }
        else if (!kept)
            Heap_Free(sPgBuf);
    }
    sPgBuf = NULL;
    sPgTemp = 0;
}

// The register patches again in every vertical blank (vblank queue, after the game's own tasks there): ThemeTask runs
// only when the game waits for the vertical blank (every other frame on 30 fps screens), and the game sets its
// registers every vertical blank (the field menu's dimming blend would come back every other frame)
// Scanline colours (sprite copy list entries with w0 bit 13, not 12/14/15): one palette entry given a colour per line
// by an H-blank DMA (channel 0, unused by the game), for a gradient the owner drew over one flat colour (the options
// menu's selected value box: one entry, its colour changing from line to line). Header: w0 = 1 << 13 | engine | layer
// << 1 | map column << 16 | first line in the cell row << 21, w1 = palette entry | box tile << 10 | its palette row <<
// 20 | colour count << 24; then colour pairs: w0 = 1 << 13 | 1 << 3 | colour << 16, w1 = next colour. Each vertical
// blank: the box's cell row is found in the layer's tile map (its first cell in that column with that tile and
// palette row), and the entry gets the owner's colours on the box's lines, its own (palette RAM, a fade's too) on the
// others; outside the theme's colour (a fade under way) all lines keep palette RAM's
static u16 *sLineTab;
static void Scanlines(void)
{
    u32 n, k;
    vu32 *dma = (vu32 *)0x040000B0;
    for (n = 0; n < sObjCopyCount; n++)
    {
        u32 w0 = sObjCopies[n].w[0], w1 = sObjCopies[n].w[1];
        if (!(w0 >> 13 & 1) || (w0 >> 12 & 1) || (w0 >> 14 & 3) || (w0 >> 3 & 1))
            continue;
        u32 eng = w0 & 1, layer = w0 >> 1 & 3, col = w0 >> 16 & 31;
        s32 off = (s32)(s8)(w0 >> 21 & 255);            // (line of the box's top from its cell row's, signed)
        u32 idx = w1 & 1023, tile = w1 >> 10 & 1023, pal = w1 >> 20 & 15, cnt = w1 >> 24 & 63;
        u32 disp = *(vu32 *)(eng ? 0x04001000 : 0x04000000), bgc = *(vu16 *)((eng ? 0x04001008 : 0x04000008) + layer * 2);
        vu16 *map = (vu16 *)((eng ? 0x06200000 : 0x06000000 + ((disp >> 27) & 7) * 0x10000) + ((bgc >> 8) & 31) * 0x800);
        u16 now = (u16)(GetBuf(idx, TRUE) & 0x7FFF);  // (what the game shows: its faded buffer)
        u32 row = 64, want = GetIndex(idx) & 0x7FFF;
        if (sLineTab == NULL && (sLineTab = PageAlloc(192 * 2)) == NULL)   // (the kept pages make room)
            return;
        for (k = 0; k < 32; k++)
            if ((map[k * 32 + col] & 1023) == tile && (map[k * 32 + col] >> 12) == pal)
            {
                row = k;
                break;
            }
        // line L shows the colour written in the H-blank before it: table[L - 1]; line 0 the colour set now
        for (k = 0; k < 192; k++)
        {
            u32 line = k + 1, c = now, j;
            if (row < 32 && now == want && (s32)line >= (s32)(row * 8) + off && (s32)line < (s32)(row * 8) + off + (s32)cnt)
            {
                j = (u32)((s32)line - (s32)(row * 8) - off);
                c = j & 1 ? sObjCopies[n + 1 + j / 2].w[1] : sObjCopies[n + 1 + j / 2].w[0] >> 16;
            }
            sLineTab[k] = (u16)c;
        }
        dma[2] = 0;                                    // (channel 0 stopped, restarted at the table's start)
        ((vu16 *)0x05000000)[idx] = now;               // (line 0)
        dma[0] = (u32)sLineTab;
        dma[1] = 0x05000000 + idx * 2;
        DC_FlushRange_(sLineTab, 192 * 2);
        dma[2] = 1 | 2u << 21 | 1u << 25 | 2u << 27 | 1u << 31;   // (1 halfword, fixed dest, repeat, H-blank, on)
        return;
    }
}

// a register patch (offset << 16 | value). BLDCNT = 0 (the dimming off: tools/rh/amoled/learn.py) only over alpha
// blending: a brightness fade the game runs with it (the battle intro's lower screen, black until it fades in) stays
static void RegW(u32 r)
{
    // (the field menus' dimming blend is switched off by its patch - the owner's pictures have none)
    *(vu16 *)(0x04000000 + (r >> 16)) = (u16)r;
}

// a palette row of one colour in palette RAM (entries 1-15): the game fading or filling it straight in palette RAM (the
// battle intro's lower screen) - not a colour to put the theme's back over: that strobed every other frame
static BOOL PalRowFlat(u32 idx)
{
    vu16 *r = PAL + (idx & ~15u);
    u32 k, c = r[1] & 0x7FFF;
    for (k = 2; k < 16; k++)
        if ((r[k] & 0x7FFF) != c)                  // (the theme's mark is no colour)
            return FALSE;
    return TRUE;
}

static volatile BOOL sSwitching;    // (ThemeTask is between two pages: the vertical blank leaves both alone)
static u32 sBgFrame, sBgPend, sEarlyOk;
static u32 sBgLoop;                 // (vertical blanks between the game's last two map copies)
static BOOL sLoopDone;              // (the main loop is at its last wait: the maps it left are copied in the next vertical blank. It
                                    // has two waits, two frames; a page found before the first - or a loop that took three
                                    // frames - had its colours on the last screen for a frame)
static u32 sLoopWait;
static BOOL sPalEarly;              // (the waiting colours are of a page EarlyTask found: they belong to the next map copies)
static BOOL sUpkeepLate;    // (the upkeep below is left to ThemeBg, after the game's map copies)
static void Upkeep(BOOL early);
static u32 sOffLate;            // (src/rh_theme.c RH_EngineBTogglePlanes)

static void MenuOpens(void)
{
    static const u16 dim[5][2] = { { 2, 0x8421 }, { 3, 0x8842 }, { 5, 0x8421 }, { 9, 0x8421 }, { 15, 0x8842 } };
    static const u16 lit[5][2] = { { 3, 0xEFB9 }, { 4, 0xDF52 }, { 5, 0xC6CB }, { 8, 0xAA25 }, { 15, 0xFFFF } };
    u32 k, r = sMenuRed - 1;
    sMenuRed = 0;
    if (sLastSig != 0x79F74C11)
        return;
    sMenuDim = r + 1;
    for (k = 0; k < 7 * 5; k++)
        if (k / 5 != r)
            PAL[768 + k / 5 * 16 + dim[k % 5][0]] = dim[k % 5][1];
    for (k = 0; k < 5; k++)
        PAL[768 + r * 16 + lit[k][0]] = lit[k][1];
    PAL[770 + r * 16] = sMenuRow[0];
    PAL[777 + r * 16] = sMenuRow[1];
    PAL[517] = 0xA203;
    PAL[915] = 0xBB23;                      // (the title's X)
    PAL[916] = 0xAEA3;
    PAL[917] = 0xA203;
    if ((PAL[225] & 0x7FFF) == 0x2D6B)      // (the upper screen's strip: its first line, dark in the open menu)
        PAL[225] = 0x0421;
}
static void RegTask_(void *task, void *data)
{
    u32 i;
    (void)task; (void)data;
    if (sOffLate)
    {
        sOffLate = 0;
        *(vu32 *)0x04001000 = (*(vu32 *)0x04001000 & 0xFFFFE0FF) | *(u32 *)0x021D21FC << 8;
        OverlaysHide();
    }
    if (!sPalMode)                              // (not under ThemeTask: it may be reading the list)
        sPassNo++;
#if RH_TEST
    gRhScreenSig.calls = gRhScreenSig.callsNow | gRhScreenSig.bytes << 12;
    gRhScreenSig.callsNow = 0;
    gRhScreenSig.bytes = 0;
    if (gRhScreenSig.dbg & 2)
        return;
#endif
    // (EarlyTask's page in a main loop of two frames, done within the first: its maps come in the next blank, and so do
    // its colours, registers and sprites - a frame early they were on the last screen)
    // (or a page still being put in as the blank comes: its colours, registers and sprites were half in for a frame)
    if ((sSwitching && sPalMode) || (sPalCommit && !sPalMode && sPalEarly && !sLoopDone && ++sLoopWait < 5))
    {
        Scanlines();
        sFrame++;
        return;
    }
    if (sPalCommit && !sPalMode)                // (a new screen's colours: all in this vertical blank)
        PalCommit();
#if RH_TEST && !RH_TIMERS
    if (sOldCount != 0 && !sPalMode)
        gRhScreenSig.t[7] |= *(vu16 *)0x04000006 << 16;    // VPROBE (done)
#endif
    for (i = 0; i < sRegCount; i++)             // (first: early in the vertical blank)
        RegW(sRegs[i]);
    Scanlines();
    // a screen whose main loop takes two frames (battles): in the blank its game work - sprites, then maps - comes in,
    // the upkeep runs after that (ThemeBg), not before: 26 scanlines that pushed the maps into the picture (torn). The
    // game's work is expected in this blank when it came in the one before the last, not the last
    // (a new page: the last one's overlay sprites out, its own in - now, with its colours; its tile patches with the
    // maps, ThemeBg, or now if the maps are there already)
    if (!sPalMode && sOvLeave)
        OverlaysHide();
    if (!sPalMode && sOldObjCount != 0)
    {
        OldObjDone();
        ObjCopies(0xFFFFFFFF, 0, NULL);
    }
    if (!sPalMode && sOldCount != 0 && !sOldWait)
        OldUndo();
    // (EarlyTask's page too: its maps come in this blank)
    sUpkeepLate = (sFrame - sBgFrame == 1 && !(sPatchNew && !sEarlyOk)) || (sEarlyOk && sPalEarly);
    // (the trainer card's sides: no map comes for two frames, the badges' new tiles go in with their colours)
    if (sPatchNew && !sPalMode && (sLastSig == 0xC4275D81 || sLastSig == 0x7DEE0E4E))
        sUpkeepLate = FALSE;
    if (*(vu16 *)0x021D1172 != 0)               // (gSystem.touchHeld)
        sPenFrame = sFrame;
    if (sMenuRed != 0 && !sPalMode)
        MenuOpens();
    if (sUpkeepLate)
        sFrame++;
    else
        Upkeep(TRUE);
}

static void Upkeep(BOOL early)
{
    u32 i;
    sUpkeepLate = FALSE;
#if RH_TEST
    if (gRhScreenSig.dbg & 64)
        goto skipRules;
#endif
    if (!sPalMode && sOldCount == 0)            // (not while ThemeTask changes them: a new screen's; ThemeBg's)
        TilePatches(FALSE);                     // (the screen's tile patches, again: the game may redraw)
    if (!sPalMode)                              // (its colours go through PalW: not alongside ThemeTask's)
        RowRules(FALSE);                        // (a selection the game moved: right away)
#if RH_TEST
skipRules:
    if (gRhScreenSig.dbg & 128)
        goto skipCopies;
#endif
    (void)sTilesFrame;                          // (the tile copies: ThemeTask)
    ObjCopies(0xFFFFFFFF, 0, NULL);                   // (the sub screen's sprites: their copy doesn't come through the hook)
#if RH_TEST
skipCopies:
    if (gRhScreenSig.dbg & 256)
    {
        sFrame += early;
        return;
    }
#endif
    sFrame += early;                            // (after the sprite pass: it compares with the last frame's copies)
    // the screen's palette index patches in palette RAM: a colour the game loads straight into it (an icon's blink,
    // the battle HP boxes) would show until ThemeTask's next run. Not over a fade step (palette RAM = the game's
    // faded buffer: fades go on, also the ones of a single row, e.g. a blinking icon). What the game loaded is what
    // the undo puts back
    for (i = 0; i < sIndexCount; i++)
    {
        u32 idx = sIndexUndo[sIndexCount + i] >> 16 & 1023;
        u32 c = ((vu16 *)0x05000000)[idx], want = IdxWantC(i, c);
        // (only the game's own colour - a load of it again, e.g. the HP boxes; a fade's steps written straight in
        // palette RAM are the game's to show: the battle intro's lower screen strobed)
        if (c != want && c != GetBuf(idx, TRUE) && !PalRowFlat(idx) && (c & 0x7FFF) == (sIndexUndo[i] & 0x7FFF)
            && !(c == 0 && PalHeldBlack(idx)))
        {
#if RH_TEST && !RH_TIMERS
            gRhScreenSig.t[11]++;               // VPROBE (RegTask: a colour loaded straight into palette RAM)
#endif
            sIndexUndo[2 * sIndexCount + i] = c & 0x7FFF;
            ((vu16 *)0x05000000)[idx] = (u16)want;
        }
        else if (c != want && !(c & IDX_MARK) && c == GetBuf(idx, FALSE) && c == (sIndexUndo[i] & 0x7FFF)
                 && !(c == 0 && PalHeldBlack(idx)))   // (black for a fade in to come: the next screen's)
        {
            // the game loaded its palette again (its buffers and palette RAM alike: no fade under way) - here, every
            // vertical blank, not only in ThemeTask: while the game loads a screen it doesn't wait for the vertical
            // blank, ThemeTask doesn't run, and the theme's colours were missing for frames (pressing FIGHT: the
            // squares behind the buttons went black for 8 frames). Only the very colour the theme replaced: another
            // colour is the game's on purpose (the summary's Cancel button, its HP bar)
            sIndexUndo[2 * sIndexCount + i] = c & 0x7FFF;
#if RH_TEST && !RH_TIMERS
            gRhScreenSig.t[10]++;               // VPROBE (RegTask: a reload)
#endif
            SetIndexNow(idx, want);
        }
    }
    {
        // the battle move buttons' colour table: darkened as soon as it is loaded (src/battle/rh_hptext.c
        // RH_MoveTable), every vertical blank - the game copies it during the FIGHT screen's load, when ThemeTask
        // doesn't run: the buttons came up white for 2 frames
        const u32 *hp = (const u32 *)0x023C4000;
        if (hp[0] != 0x54504852 || hp[1] != 0x31545854)
            sHpReady = FALSE;
        else if (sHpReady && hp[6] == 0x4C424154)
            ((void (*)(void))hp[7])();
    }
}

// The Trainer Card's signature (its back, sub BG3: 192 tiles of 256 colours): the game draws it in colour 1, black on white there,
// also a blue of the pattern around the card: dark blue on this theme's black panel. Its pixels take entry 241, the page's white.
// All of it as the page comes up, then a 16th of it a frame
static void CardSignature(BOOL all)
{
    static u32 sAt;
    vu16 *t = (vu16 *)(0x06200000 + (*(vu16 *)0x0400100E >> 2 & 15) * 0x4000 + 64);
    u32 i = 0, n = 192 * 32;
    if ((*(vu32 *)0x04001000 & 7) != 5)
        return;
    if (!all)
    {
        sAt = (sAt + 1) & 15;
        i = sAt * 384;
        n = i + 384;
    }
    for (; i < n; i++)
    {
        u32 w = t[i];
        if (w != 0 && ((w & 0xFF) == 1 || w >> 8 == 1))
            t[i] = (u16)(((w & 0xFF) == 1 ? 241 : w & 0xFF) | (w >> 8 == 1 ? 241 << 8 : w & 0xFF00));
    }
}

static u32 sLastBase;       // the fingerprint before a version's colour went in (FindPage)
static u32 sEarly;                 // (EarlyTask: the game's map buffers fingerprinted before its vertical blank copy)
static u32 sCardSig;
static u32 sDexSig, sDexAt;          // (the Pokedex search at work: its fingerprint, since when)
static BOOL sNewShown;              // (ThemeTaskRun put a new screen's page in)
                                   // (sEarlyOk: EarlyTask found the maps about to be copied to be the shown page's: ThemeBg patches them)
static void ThemeTaskRun(void *task, void *data)
{
    u32 theme = RHCT_UiTheme(), sig, i, shown = 0;
    sHoldTick++;                               // (ThemeTask's runs)
    (void)task; (void)data;
    LevelUpWindow(theme == RH_THEME_AMOLED);
    // (the main loop: no overlay is half read here)
    sHpReady = ((const u32 *)0x023C4000)[0] == 0x54504852 && ((const u32 *)0x023C4000)[1] == 0x31545854;
    if (theme != RH_THEME_AMOLED && theme != RH_THEME_IDS)
        return;
#if RH_TEST
    if (gRhScreenSig.dbg & 1)
        return;
#endif
#if RH_TEST && !RH_TIMERS
    gRhScreenSig.t[13] = *(vu16 *)0x04000006 | sHoldTick << 16;   // VPROBE (test builds: where in the frame it runs)
#endif
    {
        // both screens at full black (master brightness down 16: a map's loading): nothing shows, the screen's
        // fingerprint changes as the maps load - looked at every 8th frame only (every frame cost the load 12 frames
        // at a door); the new screen's page is still in before the fade in
        static u32 sDark;
        u16 b0 = *(vu16 *)0x0400006C, b1 = *(vu16 *)0x0400106C;
        if ((b0 >> 14) == 2 && (b0 & 31) >= 16 && (b1 >> 14) == 2 && (b1 & 31) >= 16)
        {
            if (sEarly)
                return;
            if ((sDark++ & 7) != 0)
                return;
        }
        else
            sDark = 0;
    }
    {
        RH_S0();
        sig = ScreenSig();
        RH_S1(5);
    }
    RH_S0();
    gRhScreenSig.sig = sig;
#if RH_TEST
    if ((sHoldTick & 15) == 0)                 // (test tools: the system heap's free bytes - every 16th run: a walk
        gRhScreenSig.patches = GF_ExpHeap_FndGetTotalFreeSize(0);   // through the heap each frame slowed test builds)
#endif
    if (theme != RH_THEME_AMOLED)
        return;
#if RH_TEST
    if (gRhScreenSig.rows == 0x45474150)       // (test tools: "PAGE" = no screen pages, for the captures learn.py reads)
        sig = 0;
#endif
    {
        // the version the entry's colour says; one without a page while the screen stays (the version's own colours
        // reached that entry) keeps the version shown. No page: the learned screen most like it (FuzzyFind)
        u32 v;
        BOOL fz = FALSE;
        // (a pressed state with a page of its own - CANCEL's, whatever the moves - is more like that one)
        sPressed = sig != 0 && FindPage(sig) == 0 && SamePressed();
        // (the Mart between two of its screens, half of each: the page shown stays)
        if (sCurCfg == 0x54F4A043 && sPgShown != 0 && sLastCfg == sCurCfg && sig != 0 && FindPage(sig) == 0
            && (FuzzyFind(sig) == 0 || !sFzClose))
        {
            if (sFrame - sKeepAt < 8)              // (a few frames only)
                sig = sLastSig;
        }
        else
            sKeepAt = sFrame;
        // (the Pokedex search at work, its form and the results sliding, the cover back over them: a fingerprint every two frames,
        // others for every text in the form. The search's page stays while it searches; from the first move on the results'
        // while they come (0x5EA4C401), theirs when the cover slides; the same with the cursor on a Pokemon, its INFO above; and the
        // list itself, half drawn over the form)
        if (sig != 0 && sPgShown != 0
            && (sCurCfg == 0xDBC2FBFF ? sLastSig == 0x48B46280 || sLastSig == 0x5EA4C401 || sLastSig == 0xDCEC4F5E
                                      : (sCurCfg == 0x14BF4851 && sLastSig == 0x3C022C83) || (sCurCfg == 0xC41DC2B7 && sLastSig == 0x95004A52))
            && FindPage(sig) == 0 && FuzzyFind(sig) == 0)
        {
            if (sLastSig != 0x48B46280 || sDexSig == 0 || sig == sDexSig)
            {
                if (sDexSig == 0)
                    sDexAt = sFrame;
                sDexSig = sig;
                sig = sLastSig;
            }
            else if (sFrame - sDexAt >= 30)
                sig = 0x5EA4C401;
        }
        else
            sDexSig = 0;
        if (sPressed && ((v = FuzzyFind(sig)) == 0 || !sFzAll || v == sLastSig))
            sig = sLastSig;
        else if (sEarly && sMenuComes != 0x300 && FindPage(sig) == 0
                 && !(((((const u32 *)0x023C4000)[0] == 0x54504852 && ((const u32 *)0x023C4000)[1] == 0x31545854)
                       || sCurCfg == 0x70F5C34A || sCurCfg == 0x54F4A043)    // (and the party: a menu with moves, Surf; the Mart)
                      && FuzzyFind(sig) != 0 && sFzGood)    // (a battle's screen with other texts: the summary's labels were white for two frames)
                 && (sOvLeave = TRUE))       // (EarlyTask: a learned screen's exact fingerprint only - the rest
            return;                             // in ThemeTask, as before: Check Moves came up with the wrong page)
        if ((i = FindPage(sig)) == 0 && sig != 0 && (v = FuzzyFind(sig)) != 0)
        {
            sig = v;
            i = FindPage(sig);
            fz = TRUE;
        }
        v = sig;
        sFuzzyNext = fz;
        if (i >> 31)
        {
            // (the key entry's colour as the game has it: where the theme's colour is in (IDX_MARK), the game's from the
            // index patches' undo - else a version that colours its own key flipped back and forth, the field menu's
            // pressed POKeMON button and the unpressed menu)
            u32 kc = PAL[i & 1023], q;
            if (kc & IDX_MARK)
                for (q = 0; q < sIndexCount; q++)
                    if ((sIndexUndo[q] >> 16 & 1023) == (i & 1023))
                    {
                        kc = sIndexUndo[2 * sIndexCount + q];
                        break;
                    }
            v = (sig ^ (kc & 0x7FFF)) * 16777619u;
            if (FindPage(v) == 0 && sig == sLastBase)
                v = sLastSig;
            else if (FindPage(v) == 0)            // (no version's colour: the default version, the owner's
                v = (sig ^ 0x8000) * 16777619u;   // unpressed picture - tools/rh/gen_rh_amoled.py)
        }
        sLastBase = sig;
        sig = v;
    }
    // (another state of the shown screen, a button's pressed frames: its fingerprint points at the same page - kept)
    if (sig != sLastSig && sPgShown != 0 && FindPage(sig) == sPgShown)
        sig = sLastSig;
    RH_S1(10);
    if (sEarly && sig == sLastSig)      // (EarlyTask: only a new screen's page, the rest in ThemeTask)
    {
        sEarlyOk = 1;
        return;
    }
    if (sig == sLastSig && sOvHid != 0)                 // (the shown page again: its overlay sprites back)
    {
        sObjOvCount = sOvHid;
        sOvHid = 0;
    }
    if (sig != sLastSig)               // (the same page found by fingerprint or by FuzzyFind: kept, no undo/redo blip)
    {
        sLastSig = sig;
        sLastCfg = sCurCfg;
        sBlkSeen = 0;
        sSwitching = TRUE;
        sShownCfg = sCurCfg;
        for (i = 0; i < 48; i++)
            sShownReg[i] = sCurReg[i];
#if RH_TEST && !RH_TIMERS
        gRhScreenSig.t[14] = *(vu16 *)0x04000006 | (sPalMode) << 15 | sHoldTick << 16;   // VPROBE
#endif
        if (sPatch != NULL)
        {
            if (sOldPatch == NULL)
            {
                // (not between the trainer card's sides: the game copies no map for two frames there, its badges' faces had the new
                // colours with the old tiles - black eyes)
                sOldWait = sEarly && sig != 0xC4275D81 && sig != 0x7DEE0E4E;
                sOldPatch = sPatch;
                sOldVal = sPatchVal;
                sOldCount = sPatchCount;
                sOldBytes += sPatchCount * PATCH_BYTES;
            }
            else
            {
                TilePatches(TRUE);
                Heap_Free(sPatch);
            }
            sPatchVal = NULL;
            sPatch = NULL;
            sPatchCount = 0;
        }
        if (sIndexUndo != NULL)
        {
            u32 i;
            for (i = sIndexCount; i-- > 0;)
            {
                // the game's buffers get what they had, palette RAM what it showed: the game can load colours
                // straight into palette RAM (the battle HP boxes), leaving a stale buffer (the intro's sky blue).
                // Only where the theme's colour (IDX_MARK) is still there: what the game loaded since (the next
                // screen's palettes, often loaded before its tile maps make it count as shown) stays
                u32 idx = sIndexUndo[i] >> 16 & 1023, ram = PalR(idx), cur = GetIndex(idx);
                // (the game's unfaded buffer gets its colour back; its faded copy and palette RAM only where no fade
                // is under way - a full colour written over a fade made the screen flash bright as it faded out:
                // leaving the battle command menu for the bag)
                if (cur & IDX_MARK)
                    SetIndexKeepFade(idx, sIndexUndo[i] & 0x7FFF, cur);
                // (the theme's without its mark: a fade brought it in - it stayed on the next screen, the map's white on
                // the marker screen's black)
                PalW(idx, (ram & IDX_MARK) || ((cur & IDX_MARK) && ram == (cur & 0x7FFF))
                              ? sIndexUndo[2 * sIndexCount + i] : ram);
            }
            sIndexCount = 0;                    // (first: RegTask may run in between)
            Heap_Free(sIndexUndo);
            sIndexUndo = NULL;
        }
        if (sRows != NULL)
        {
            Heap_Free(sRows);
            sRows = NULL;
        }
        if (sRegs != NULL)
        {
            sRegCount = 0;                      // (first: RegTask may run in between)
            Heap_Free(sRegs);
            sRegs = NULL;
        }
        if (sObjCopies != NULL)
        {
            u32 n_;
            BOOL later = sOldObj == NULL && (sObjOvCount | sOvHid) != 0;    // (overlay sprites: until the new page shows)
            for (i = 0; i < sObjCopyCount; i++) // (the copies' places empty again: the next screen's may be there)
                if (sObjCopies[i].mine && (sObjCopies[i].w[0] >> 12 & 1))
                    continue;                   // (a pixel patch: no place of its own)
                else if (later && (sObjCopies[i].w[0] >> 14 & 3))
                    continue;
                else if (sObjCopies[i].mine && (sObjCopies[i].w[0] >> 15 & 1))
                    *(vu32 *)(((sObjCopies[i].w[0] & 1) ? 0x06600000 : 0x06400000) + (sObjCopies[i].w[0] >> 16) * 4) = 0;
                else if (sObjCopies[i].w[0] >> 14 & 1)
                {
                    if (sObjCopies[i].mine >= 2 && sObjCopies[i].mine != 0xFFFFFFFF)   // (its slot parked, hidden)
                        ((vu16 *)0x07000000)[((sObjCopies[i].w[0] & 1 ? 128 : 0) + sObjCopies[i].mine - 2) * 4] = 0x200;
                }
                else if (sObjCopies[i].mine)
                {
                    u32 w1 = sObjCopies[i].w[1], eng = sObjCopies[i].w[0] & 1, k;
                    u32 sh = 5 + (*(vu32 *)(eng ? 0x04001000 : 0x04000000) >> 20 & 3);
                    vu32 *vd = (vu32 *)((eng ? 0x06600000 : 0x06400000) + ((w1 & 1023) << sh));
                    for (k = 0; k < (w1 >> 16 & 255) * 8; k++)
                        vd[k] = 0;
                }
            for (i = 0; i < sObjCopyCount; i++) // (scanline colours: the H-blank DMA off, the entry the game's again)
                if ((sObjCopies[i].w[0] >> 13 & 1) && !(sObjCopies[i].w[0] >> 12 & 1) && !(sObjCopies[i].w[0] >> 14 & 3)
                    && !(sObjCopies[i].w[0] >> 3 & 1))
                {
                    *(vu32 *)0x040000B8 = 0;
                    PalW(sObjCopies[i].w[1] & 1023, GetBuf(sObjCopies[i].w[1] & 1023, TRUE));
                }
            n_ = sObjCopyCount;
            sOvHid = 0;
            sObjCopyCount = 0; sObjActCount = 0; sObjKeyCount = 0; sObjOvCount = 0;   // (first: the OAM hook may run in between)
            if (later)
            {
                sOldObj = sObjCopies;
                sOldObjCount = n_;
                sOldBytes += n_ * sizeof(struct ObjCopy);
            }
            else
                Heap_Free(sObjCopies);
            sObjCopies = NULL;
        }
        if (sRules != NULL)
        {
            RowRules(TRUE);
            sRuleCount = 0;                     // (first: RegTask may run in between)
            Heap_Free(sRules);
            sRules = NULL;
        }
        MenuOpensUndo();
        sFuzzyShown = sFuzzyNext;
        ShowScreen(sig);
        shown = 1;
        sNewShown = TRUE;
        sEarlyOk = sEarly;
        ObjCopyTiles();                         // (a new screen's copies right away: no frame without them)
#if RH_TEST && !RH_TIMERS
        gRhScreenSig.t[15] = *(vu16 *)0x04000006 | sHoldTick << 16;   // VPROBE
#endif
        // (the maps' cached parts were hashed with the old screen's patches undone: hash them again)
        for (i = 0; i < 8; i++)
            sMapQuick[i][0] = sMapQuick[i][1] = sMapQuick[i][2] = sMapQuick[i][3] = 0;
    }
    RH_S1(11);
    // the tile patches: a new screen's in RegTask, in the vertical blank (written here, mid-frame, it showed torn);
    // else here too - the game copies a redrawn map in its own vertical blank, after RegTask's (pressing BAG: FIGHT's
    // red outline was gone for 2 frames)
    if (!shown)
        TilePatches(FALSE);
    RH_S1(6);
    ApplyRows();
    {
        u32 i, blk = 4;
        BOOL cleared = FALSE;
        for (i = 0; i < sIndexCount; i++)
        {
            // the theme writes its colours with IDX_MARK: an entry without it was loaded by the game after the screen
            // showed (even in the very colour wanted), and its new colour is the one to put back on undo, not what
            // the entry held before the load (e.g. the battle intro's sky under the HP boxes)
            u32 idx = sIndexUndo[sIndexCount + i] >> 16 & 1023;
            u32 c = GetIndex(idx), want = IdxWantC(i, c);
            if (idx >> 8 != blk)
            {
                blk = idx >> 8;
                cleared = PalCleared(idx);
            }
            if (c == 0 && cleared)
                continue;
            if (c != want)
            {
                if (!(c & IDX_MARK))            // (else the theme's own, of the icon's other state: IdxWantC)
                {
                    sIndexUndo[i] = idx << 16 | (c & 0x7FFF);
                    sIndexUndo[2 * sIndexCount + i] = c & 0x7FFF;
                }
                SetIndexKeepFade(idx, want, c);
            }
            // (loaded straight into palette RAM: RegTask, every vertical blank)
        }
    }
    if (sLastSig == 0xC4275D81)                 // (33_trainer_card_back)
    {
        CardSignature(sCardSig == 0);
        sCardSig = 1;
    }
    else
        sCardSig = 0;
    RH_S1(7);                                   // (the rows and index patches)
    ObjCopyTiles();                             // (sprite tile copies: once a frame, in the main loop)
    RH_S1(8);
    RowRules(FALSE);
    RH_S1(9);
    // the register patches after the game's main loop too (it may set its registers there, after RegTask's vertical
    // blank: the field menu's dimming blend came back every other frame)
    for (i = 0; i < sRegCount; i++)
        RegW(sRegs[i]);
    {
        const u32 *hp = (const u32 *)0x023C4000;    // the battle overlay's parts (src/battle/rh_hptext.c)
        // (the register patches: RegTask, every vertical blank)
        sCmMap = 0;
        if (hp[0] == 0x54504852 && hp[1] == 0x31545854)
        {
            sCmMap = ((u32 (*)(void))hp[5])();      // battle move buttons (the Check Moves map it re-pointed, or 0)
            RH_S1(12);
            ((void (*)(void))hp[2])();              // HP-box text
            RH_S1(13);
        }

    }
}

static BOOL sEarlyShown;            // (EarlyTask put a new screen's page in: ThemeTask's next run)
static void ThemeTask_(void *task, void *data)
{
    sPassNo++;
    // (every colour the theme writes from here: into palette RAM in the next vertical blank - PalW)
    sPalMode = 1;                               // (RegTask leaves palette RAM alone)
    OldFree();
    if (sPalCommit)
    {
        PalCommit();                            // (the last run's colours not in yet: now, with its tile patches)
        if (sPatchNew && !sEarly)
            TilePatches(FALSE);
    }
    // (EarlyTask has just put a new page in, before this blank's maps: the game's turn first. Looking the whole screen
    // over again took 170 lines here, and what the game does next - the moves screen: a layer off - came a frame late)
    if (!sEarly && sEarlyShown)
        sEarlyShown = FALSE;
    else
    {
        ThemeTaskRun(task, data);
        sEarlyShown = sEarly && sNewShown;
        sPalEarly = sEarlyShown;
    }
    sPalCommit = 1;                             // (RegTask: PalCommit)
    sPalMode = 0;
    sSwitching = FALSE;
    // a new screen's page that was done only after this vertical blank's RegTask, still in the blank: in now, not a
    // frame later (the battle bag's item list, recognised once it shows: a second frame of the last screen's colours).
    // Not EarlyTask's: that screen's maps come in the next blank
#if RH_TEST && !RH_TIMERS
    if (sNewShown)
        gRhScreenSig.t[15] = *(vu16 *)0x04000006 | sHoldTick << 16;   // VPROBE (where the pass ended)
#endif
    if (sNewShown && !sEarly && (*(vu16 *)0x04000006 >= 192 || *(vu16 *)0x04000006 < 8))
    {
        PalCommit();
        OldUndo();
        TilePatches(FALSE);
        if (sOldObjCount != 0)
        {
            OldObjDone();
            ObjCopies(0xFFFFFFFF, 0, NULL);
        }
    }
    sNewShown = FALSE;
}


// A new screen's page in the same vertical blank as the game's copy of its maps: the game fills its map buffers
// (BgConfig) in its main loop and copies them in its vertical blank (BgConfig_HandleScheduledScrollAndTransferOps,
// arm9 0x0201EEB4, hooked: RH_BgHandleScheduled), ThemeTask only ran after that - the frame the game showed a new
// screen had the last screen's colours (pressing BAG in a battle: vanilla white for a frame). EarlyTask runs at the
// end of the game's main loop (the main task queue, last): the maps about to be copied are fingerprinted from the
// buffers; a new page goes in then (its colours committed in the vertical blank, its tile patches after the copy)
// No map waiting for the vertical blank: the whole pass then runs here, after the game's work, instead of before it in
// ThemeTask (which made the game's own map writes at the start of its main loop - the battle bag's pressed buttons -
// come some 100 lines later, in the middle of the picture: torn)
static BOOL sLateDone;      // (the pass ran in here: ThemeTask, once per main loop too, leaves its one out)
static u8 *sBgl;            // the game's BgConfig (the last one copied)
static void EarlyTask_(void *task, void *data)
{
    u32 pend, k, n = 0;
    u8 *bgl = sBgl;
    sEarlyOk = 0;
    // (a loop that took several frames - a screen's load, the battle bag's item list - counts too when it leaves maps
    // to copy: that screen came up a frame before its colours)
    if (bgl == NULL || sFrame - sBgFrame > 60 || RHCT_UiTheme() != RH_THEME_AMOLED)
        return;
    pend = *(vu16 *)(bgl + 6) & 0xFF;
    // (not behind black - master brightness down, a load between two fades: nothing shows, and the screen's palettes may
    // still be on their way: the Pokedex list's label lost its shadow, and it opened a frame later)
    if (sFrame - sBgFrame > 1 && (pend == 0 || (*(vu16 *)0x0400006C & 31) != 0 || (*(vu16 *)0x0400106C & 31) != 0))
        return;
    if (pend == 0)
    {
        ThemeTask_(task, data);
        sLateDone = TRUE;
        return;
    }
    for (k = 0; k < 8; k++)
    {
        const u16 *buf = *(const u16 **)(bgl + 8 + k * 0x2C);
        u32 size = *(u32 *)(bgl + 8 + k * 0x2C + 4);
        sOvr[k] = NULL;
        if ((pend >> k & 1) && (u32)buf >= 0x02000000 && (u32)buf < 0x02400000 && size >= 0x600 && size <= 0x2000)
        {
            sOvr[k] = buf;
            n++;
        }
    }
    if (n != 0)
    {
        sEarly = 1;
        sMenuComes = 0;
        if (sOvr[4] != NULL && (*(vu32 *)0x04001000 >> 8 & 3) == 0
            && ((const u32 *)0x023C4000)[0] == 0x54504852 && ((const u32 *)0x023C4000)[1] == 0x31545854)
            sMenuComes = sOvr[5] != NULL ? 0x300 : 0x100;
        ThemeTask_(task, data);
        sEarly = 0;
        // (its 1150 tile patches are of tiles only the layers still off use: now, not in the blank, where they pushed the
        // game's copies 40 lines into the picture)
        if (sMenuComes && sPatchNew && sOldCount == 0)
            TilePatches(FALSE);
        sMenuComes = 0;
        for (k = 0; k < 8; k++)
            sOvr[k] = NULL;
    }
}

// The Mart writes its buttons' labels (CANCEL, 1/ 1) in the entry its message boxes are filled with, 15 of two rows: white,
// and black from the very frame a message box comes (the boxes were white until the next page was there, the labels black)
static void MartFill(void)
{
    static BOOL sBagBox;
    if (*(vu16 *)0x04001008 == 0x1F10)         // (the bag: its CANCEL and the shop's "I can pay" box, both in row 11)
    {
        BOOL b = ((const u16 *)0x0620F800)[32 + 20] >> 12 == 11;
        if (b != sBagBox && (PAL[689] & 0x7FFF) == 0x7FFF)
        {
            sBagBox = b;
            SetIndex(703, b ? 0 : 0x7FFF);
            for (u32 j = 0; j < sIndexCount; j++)
                if ((sIndexUndo[sIndexCount + j] >> 16 & 1023) == 703)
                    sIndexUndo[sIndexCount + j] = (sIndexUndo[sIndexCount + j] & 0xFFFF0000) | (b ? 0 : 0x7FFF);
        }
        return;
    }
    u32 r, k, box = ((const u16 *)0x06200000 + (*(vu16 *)0x04001008 >> 8 & 31) * 0x400)[32 + 20] >> 12;
    if (*(vu16 *)0x04001008 != 0x0D00)
        return;
    {
        // (its labels - rows 21, 22 - until the next page, which has them in a row of their own, is there: the other
        // font row, 11, white; back before that page's patches look for them)
        vu16 *cell = (vu16 *)0x06206800 + 21 * 32;
        BOOL next = box != 12;
        for (k = 0; k < sPatchCount && !next; k++)
            next = PW(sPatch[k]) == cell + 14 || PW(sPatch[k]) == cell + 24;
        for (k = 12; k < 64; k++)
            if ((k & 31) >= 12 && cell[k] >> 12 == (next ? 11 : 12))
                cell[k] = (u16)((cell[k] & 0xFFF) | (next ? 12 : 11) << 12);
    }
    for (r = 11; r <= 12; r++)
    {
        u32 idx = 512 + r * 16 + 15, c = GetIndex(idx), want = box == r ? 0 : 0x7FFF;
        if ((c & 0x7FFF) != want && (PAL[idx - 14] & 0x7FFF) == 0x7FFF)     // (not in a fade)
            SetIndex(idx, want);
        for (k = 0; k < sIndexCount; k++)          // (and the shown page's own colour for it, or it comes back)
            if ((sIndexUndo[sIndexCount + k] >> 16 & 1023) == idx)
                sIndexUndo[sIndexCount + k] = (sIndexUndo[sIndexCount + k] & 0xFFFF0000) | want;
    }
}

static void ThemeBg_(void *bgl, u32 phase)
{
    if (phase == 0)
    {
        sBgl = (u8 *)bgl;
        sBgLoop = sFrame - sBgFrame;
        sBgFrame = sFrame;
        sBgPend = *(vu16 *)((u8 *)bgl + 6) & 0xFF;
    }
    else
    {
#if RH_TEST && !RH_TIMERS
        u32 l0 = *(vu16 *)0x04000006, had = sOldCount;
#endif
        if (!sPalMode)
            OldUndo();
#if RH_TEST && !RH_TIMERS
        if (had != 0)
            gRhScreenSig.t[9] = l0 | *(vu16 *)0x04000006 << 16;    // VPROBE (the old patches' undo, after the maps)
#endif
        if (sBgPend != 0 && (sCurCfg == 0x54F4A043 || sCurCfg == 0xD0DB2015) && !sPalMode && RHCT_UiTheme() == RH_THEME_AMOLED)
            MartFill();
        if (sBgPend != 0 && sEarlyOk && !sPalMode)
            TilePatches(FALSE);         // (the maps just copied: the shown screen's tile patches on them, before they show)
        // (Check Moves: its cards' type colours with its map - the sprites are in already - not a loop later)
        if (sBgPend != 0 && !sPalMode && *(vu16 *)0x0400100C == 0x010A && ((const u32 *)0x023C4000)[0] == 0x54504852
            && ((const u32 *)0x023C4000)[1] == 0x31545854 && sHpReady && RHCT_UiTheme() == RH_THEME_AMOLED)
            sCmMap = ((u32 (*)(void))((const u32 *)0x023C4000)[5])();
        if (sUpkeepLate)
            Upkeep(FALSE);
        sEarlyOk = 0;       // (only the maps EarlyTask looked at: another screen's got the last page's patches - Check Moves)
    }
}
static void ThemeTask(void *task, void *data);
static void RegTask(void *task, void *data);
static void EarlyTask(void *task, void *data);
// The field menu's lower right button (narc 14 file 70): its white label panel and its round A letter share entries
// 13-15 - the panel dark, the letter went dark with it while people talk (NEXT: no page of the owner's). The letter
// gets entries of its own when the tiles are loaded, those the owner's CHECK page gives it: 15 -> 1, 14 -> 3, 13 -> 4
// (colours: tools/rh/gen_rh_amoled.py)
static void ButtonLetter(u32 *tiles)
{
    // (tiles 204, 208 have the panel from their pixel 4 on)
    static const u8 list[] = { 202, 203, 206, 207, 204, 208, 244, 245, 246, 248, 249, 250 };
    u32 i, w, q;
    for (i = 0; i < sizeof(list); i++)
        for (w = 0; w < 8; w++)
        {
            u32 *d = tiles + list[i] * 8 + w, v = *d, end = (list[i] == 204 || list[i] == 208) ? 4 : 8;
            for (q = 0; q < end; q++)
            {
                u32 e = v >> (q * 4) & 15;
                if (e >= 13)
                    v ^= (e ^ (e == 15 ? 1 : e == 14 ? 3 : 4)) << (q * 4);
            }
            *d = v;
        }
}

// The YES / NO buttons (narc 152 file 1): the letters' insides have the button face's entry 2, dark in this theme; they
// get entry 7, unused by that art (white: tools/rh/gen_rh_amoled.py). { tile, a bit per pixel of each of its lines }
static void YesNoLetters(u32 *tiles)
{
    static const struct { u8 tile, line[8]; } in[] = {
        { 7, { 0x00, 0x00, 0x00, 0x00, 0x80, 0x80, 0x80, 0x00 } },
        { 8, { 0x00, 0x00, 0x00, 0x00, 0xC8, 0x48, 0x48, 0x45 } },
        { 9, { 0x00, 0x00, 0x00, 0x00, 0xC7, 0x20, 0x20, 0x20 } },
        { 10, { 0x00, 0x00, 0x00, 0x00, 0x01, 0x02, 0x00, 0x00 } },
        { 12, { 0x00, 0x00, 0x00, 0x00, 0x44, 0x44, 0x4C, 0x4C } },
        { 13, { 0x00, 0x00, 0x00, 0x00, 0x1C, 0x22, 0x22, 0x22 } },
        { 23, { 0xC5, 0x42, 0x42, 0x42, 0xC2, 0x00, 0x00, 0x00 } },
        { 24, { 0xC7, 0x00, 0x00, 0x20, 0xC7, 0x00, 0x00, 0x00 } },
        { 25, { 0x01, 0x02, 0x02, 0x02, 0x01, 0x00, 0x00, 0x00 } },
        { 27, { 0x54, 0x64, 0x64, 0x44, 0x44, 0x00, 0x00, 0x00 } },
        { 28, { 0x22, 0x22, 0x22, 0x22, 0x1C, 0x00, 0x00, 0x00 } },
        { 37, { 0x00, 0x00, 0x00, 0x00, 0x80, 0x80, 0x80, 0x00 } },
        { 38, { 0x00, 0x00, 0x00, 0x00, 0xC8, 0x48, 0x48, 0x45 } },
        { 39, { 0x00, 0x00, 0x00, 0x00, 0xC7, 0x20, 0x20, 0x20 } },
        { 40, { 0x00, 0x00, 0x00, 0x00, 0x01, 0x02, 0x00, 0x00 } },
        { 42, { 0x00, 0x00, 0x00, 0x00, 0x44, 0x44, 0x4C, 0x4C } },
        { 43, { 0x00, 0x00, 0x00, 0x00, 0x1C, 0x22, 0x22, 0x22 } },
        { 53, { 0xC5, 0x42, 0x42, 0x42, 0xC2, 0x00, 0x00, 0x00 } },
        { 54, { 0xC7, 0x00, 0x00, 0x20, 0xC7, 0x00, 0x00, 0x00 } },
        { 55, { 0x01, 0x02, 0x02, 0x02, 0x01, 0x00, 0x00, 0x00 } },
        { 57, { 0x54, 0x64, 0x64, 0x44, 0x44, 0x00, 0x00, 0x00 } },
        { 58, { 0x22, 0x22, 0x22, 0x22, 0x1C, 0x00, 0x00, 0x00 } }
    };
    u32 i, w, q;
    for (i = 0; i < sizeof(in) / sizeof(in[0]); i++)
        for (w = 0; w < 8; w++)
            for (q = 0; q < 8; q++)
                if (in[i].line[w] >> q & 1)
                    tiles[in[i].tile * 8 + w] = (tiles[in[i].tile * 8 + w] & ~(15u << (q * 4))) | 7u << (q * 4);
}

static void ThemePalette(u32 narcId, s32 fileId, u8 *data, u32 fileSize)
{
    if (!sTaskMade)
    {
        sTaskMade = SysTask_CreateOnVWaitQueue(ThemeTask, NULL, 0) != NULL
                    && SysTask_CreateOnVBlankQueue(RegTask, NULL, 0x7FFFFFFF) != NULL
                    && CreateSysTask_(EarlyTask, NULL, 0x7FFFFFFF) != NULL;
    }
    u32 theme, size, start, ctx;
    if (narcId == 14 && fileId == 70 && data != NULL && fileSize >= 0x30 + 252 * 32 && *(u32 *)data == 0x4E434752
        && RHCT_UiTheme() == RH_THEME_AMOLED)
    {
        ButtonLetter((u32 *)(data + 0x30));
        return;
    }
    if (narcId == 77 && fileId == 2 && data != NULL && fileSize >= 0x30 + 272 * 32 && *(u32 *)data == 0x4E434752
        && RHCT_UiTheme() == RH_THEME_AMOLED)
    {
        // (the battle bag's buttons while pressed, two steps: the thin frame has entry 14, also a shade of the other buttons'
        // faces: 9; the ring around it 4, the grey of the other buttons' corners: 6, black - the owner's 69)
        static const struct { u16 tile, n; } at[] = { { 6, 8 }, { 38, 1 }, { 42, 1 }, { 70, 1 }, { 74, 1 }, { 102, 1 }, { 106, 1 }, { 134, 8 }, { 158, 2 }, { 176, 5 }, { 183, 1 }, { 269, 3 } };
        u32 i, w, q, v;
        for (i = 0; i < sizeof(at) / sizeof(at[0]); i++)
            for (w = 0; w < at[i].n * 8u; w++)
            {
                u32 *d = (u32 *)(data + 0x30) + at[i].tile * 8 + w;
                for (q = 0; q < 32; q += 4)
                    if ((v = *d >> q & 15) == 14 || v == 4)
                        *d ^= (v == 14 ? 14u ^ 9 : 4u ^ 6) << q;
            }
        return;
    }
    if (narcId == 68 && fileId == 58 && data != NULL && fileSize >= 0x30 + 288 * 32 && *(u32 *)data == 0x4E434752
        && RHCT_UiTheme() == RH_THEME_AMOLED)
    {
        // (the Pokedex search's form and its grid, both screens: their white is the texts' entry 2: 3, black - the texts stay white
        // wherever the form slides)
        u32 i, q, *d = (u32 *)(data + 0x30);
        for (i = 0; i < 288 * 8; i++)
            for (q = 0; q < 32; q += 4)
                if ((d[i] >> q & 15) == 2)
                    d[i] ^= 1u << q;
        return;
    }
    if (narcId == 68 && fileId == 1 && data != NULL && fileSize >= 0x30 + 280 * 32 && *(u32 *)data == 0x4E434752
        && RHCT_UiTheme() == RH_THEME_AMOLED)
    {
        // (the Pokedex' list and the strip of its cover: START's and INFO's white was entry 15 with the cover's texts, its outline 15 in the
        // owner's dark - the game writes the texts and this file again under the shown page, their patches came a frame late. The
        // letters 15, white, their outline 2, the strip's edge 12 instead of the letters' 1. { tile, entry 1's, 2's, 12's, 15's })
        static const u8 to[][5] = {
            { 27, 1, 15, 12, 2 }, { 28, 1, 15, 12, 2 }, { 29, 1, 15, 12, 2 }, { 30, 1, 15, 12, 2 }, { 31, 1, 15, 12, 2 },
            { 65, 1, 15, 12, 2 }, { 66, 1, 15, 12, 2 }, { 67, 12, 15, 6, 2 },
            { 228, 15, 2, 12, 2 }, { 245, 15, 2, 12, 2 }, { 247, 15, 2, 12, 2 }, { 249, 15, 2, 12, 2 }, { 251, 15, 2, 12, 2 }, { 253, 15, 2, 12, 2 },
            { 229, 15, 2, 12, 15 }, { 246, 15, 2, 12, 15 }, { 248, 15, 2, 12, 15 }, { 250, 15, 2, 12, 15 }, { 252, 15, 2, 12, 15 }, { 254, 15, 2, 12, 15 },
            { 32, 12, 2, 6, 15 }, { 33, 12, 2, 6, 15 }, { 41, 12, 2, 6, 15 }, { 42, 12, 2, 6, 15 }, { 43, 12, 2, 6, 15 }, { 63, 12, 2, 6, 15 } };
        u32 i, k, q, *d = (u32 *)(data + 0x30);
        for (k = 0; k < sizeof(to) / sizeof(to[0]); k++)
            for (i = 0; i < 8; i++)
            {
                u32 *w = d + to[k][0] * 8 + i, v = *w;
                for (q = 0; q < 32; q += 4)
                {
                    u32 e = v >> q & 15, t = e == 1 ? to[k][1] : e == 2 ? to[k][2] : e == 12 ? to[k][3] : e == 15 ? to[k][4] : e;
                    v ^= (e ^ t) << q;
                }
                *w = v;
            }
        d[254 * 8 + 2] ^= (15u ^ 12u) << 16;
        return;
    }
    if (narcId == 68 && fileId == 17 && data != NULL && fileSize >= 0x30 + 128 * 32 && *(u32 *)data == 0x4E434752
        && RHCT_UiTheme() == RH_THEME_AMOLED)
    {
        // (the Pokedex' cover: its ring shares entry 2 with the white title of the list it slides off: 14, which neither uses)
        u32 i, q, *d = (u32 *)(data + 0x30);
        for (i = 0; i < 128 * 8; i++)
            for (q = 0; q < 32; q += 4)
                if ((d[i] >> q & 15) == 2)
                    d[i] ^= 12u << q;
        return;
    }
    if (narcId == 68 && fileId == 4 && data != NULL && fileSize >= 0x30 + 192 * 32 && *(u32 *)data == 0x4E434752
        && RHCT_UiTheme() == RH_THEME_AMOLED)
    {
        // (the Pokedex' bottom bar, AREA SIZE FORMS BACK and SEARCH CRY DETAILS QUIT OPEN: its letters share entry 3 with the
        // buttons' edges: 4, white. Its tiles, a bit each:)
        static const u32 at[] = { 0xF3DEC318, 0xF79F1E3C, 0x079E78FF, 0x07F79E1B, 0x03F02F80, 0x03F001E7 };
        u32 i, q, *d = (u32 *)(data + 0x30);
        for (i = 0; i < 192 * 8; i++)              // (four of them, 3 4 14 15, have the button's edge in their first two rows)
            if (at[i >> 8] >> (i >> 3 & 31) & 1 && (i >= 16 * 8 || (i & 7) >= 2 || (i >> 3) == 8 || (i >> 3) == 9))
                for (q = 0; q < 32; q += 4)
                    if ((d[i] >> q & 15) == 3)
                        d[i] ^= 7u << q;
        return;
    }
    if (narcId == 165 && fileId == 1 && data != NULL && fileSize >= 0x30 + 27 * 32 && *(u32 *)data == 0x4E434752
        && RHCT_UiTheme() == RH_THEME_AMOLED)
    {
        // (the pop-up menus: the frame below the selected line is drawn in the text's white, entry 1: the frame's, 14)
        u32 i, q, *d = (u32 *)(data + 0x30);
        for (i = 0; i < 27 * 8; i++)
            for (q = 0; q < 32; q += 4)
                if ((d[i] >> q & 15) == 1)
                    d[i] ^= 15u << q;
        return;
    }
    if (narcId == 19 && fileId == 6 && data != NULL && fileSize >= 0x30 + 96 * 32 && *(u32 *)data == 0x4E434752
        && RHCT_UiTheme() == RH_THEME_AMOLED)
    {
        // (Pokemon Storage, upper screen: the panels' frames share entry 1 with the moves' text: 12, which nothing uses)
        u32 i, q, *d = (u32 *)(data + 0x30);
        for (i = 0; i < 96 * 8; i++)
            for (q = 0; q < 32; q += 4)
                if ((d[i] >> q & 15) == 1)
                    d[i] ^= 13u << q;
        return;
    }
    if (narcId == 162 && fileId == 1 && data != NULL && fileSize >= 0x30 + 178 * 32 && *(u32 *)data == 0x4E434752
        && RHCT_UiTheme() == RH_THEME_AMOLED)
    {
        // (the summary's Switch button: its edges share entry 7 with the white frames of the owner's page: 6, its face's)
        u32 i, q, *d = (u32 *)(data + 0x30);
        for (i = 174 * 8; i < 178 * 8; i++)
            for (q = 0; q < 32; q += 4)
                if ((d[i] >> q & 15) == 7)
                    d[i] ^= 1u << q;
        return;
    }
    if (narcId == 152 && fileId == 1 && data != NULL && fileSize >= 0x30 + 60 * 32 && *(u32 *)data == 0x4E434752
        && RHCT_UiTheme() == RH_THEME_AMOLED)
    {
        YesNoLetters((u32 *)(data + 0x30));
        return;
    }
    if (data == NULL || data[0] != 'R' || data[1] != 'L' || data[2] != 'C' || data[3] != 'N')
        return;
    theme = RHCT_UiTheme();
    if ((theme != RH_THEME_AMOLED && theme != RH_THEME_IDS) || IsArt(narcId))
        return;                                              // Default (and Randomizer, for now): untouched
    // NCLR: TTLP section at 0x10; its data at 0x18: format, extPltt, size, offset of the colours (from 0x18)
    // (the size field is often bigger than the file: never write past its end)
    size = *(u32 *)(data + 0x20);
    start = 0x18 + *(u32 *)(data + 0x24);
    if (fileSize < 0x28 || start >= fileSize)
        return;
    if (size > fileSize - start)
        size = fileSize - start;
    ctx = NextContext(narcId, fileId);
#if RH_TEST
    if (theme == RH_THEME_IDS)
    {
        IdColours(narcId, fileId, 0, (u16 *)(data + start), size / 2, ctx);
        return;
    }
#endif
    ThemeRead(narcId, fileId, start, size, data + start, TRUE, ctx);
    if (narcId == 68 && (fileId == 2 || fileId == 18))
    {
        // (the Pokedex: two entries nothing uses in Default, magenta, that the SIZE page's art is given - its colours come a
        // frame after its tiles when the page is opened again, or from AREA)
        u16 *c = (u16 *)(data + start) + (fileId == 2 ? 161 : 58);
        if (((u8 *)c - data) + 2 <= (s32)fileSize && (*c & 0x7FFF) == 0x7C1F)
            *c = fileId == 2 ? 0x7FFF : 7 | 7 << 5 | 7 << 10;
        // (the round A of AREA and CANCEL, white; black on the cover: loaded first, or its own page's)
        if (fileId == 2 && ctx != 43031 && ((u8 *)(c + 2) - data) + 2 <= (s32)fileSize)
            c[2] = 0x7FFF;
    }
    if ((narcId == 101 && fileId == 4) || (narcId == 241 && fileId == 0))
    {
        // (the Hall of Fame and the Unown Report load the font before their own colours, and write with the font's fill colour)
        u32 r;
        for (r = 0; r < 1024; r += 16)
            if ((PAL[r + 1] & 0x7FFF) == 0x7FFF && (PAL[r + 15] & 0x7FFF) == 0)
            {
                PAL[r + 2] = 11 | 11 << 5 | 11 << 10;
                PAL[r + 15] = 0x7FFF;
            }
    }
    ThemeCodeColours();
}

// Sprite copies (tools/rh/amoled/learn.py OBJ_COPIES): sprites drawn with the same tiles twice, flipped, that the owner
// coloured differently (the bag's selected-item frame: its bottom half is its top half upside down, the owner's bottom
// edge darker). The flipped sprites are pointed at a copy of their tiles in free OBJ VRAM (written only where those
// tiles are empty or the copy), with one entry moved to a spare one. Each: { w0 = engine | palette << 4 | vflip << 8 |
// first tile << 16, w1 = copy's first tile | tile count << 16 | entry << 24 | spare entry << 28 }. Tile count 0: a
// palette move instead (sprites sharing a row's entries with others the owner coloured otherwise: the sprite of that
// first tile (and x, w1 bits 4-13: 1 + x, 0 any) goes to palette row w1 & 15, a copy of its row with the owner's
// colours, set by index patches).
// tiles: once per frame (RegTask: the game also copies single sprites, many times a frame); sprites: after every copy
// of the game's sprites
// the overlay sprites leave the picture before the page does
static void OverlaysHide(void)
{
    u32 n = sObjOvCount;
    sOvLeave = FALSE;
    if (n == 0)
        return;
    sObjOvCount = 0;                               // (their tiles go with the page)
    sOvHid = n;
    while (n-- > 0)
    {
        struct ObjCopy *o = &sObjCopies[sObjOv[n]];
        if (o->mine >= 2 && o->mine != 0xFFFFFFFF)
            ((vu16 *)0x07000000)[((o->w[0] & 1 ? 128 : 0) + o->mine - 2) * 4] = 0x200;
    }
}

// is an overlay tile word the last screen's, still there until the new one shows
static BOOL OldObjHas(u32 w0)
{
    u32 i;
    for (i = 0; i < sOldObjCount; i++)
        if (((sOldObj[i].w[0] ^ w0) & 0xFFFF8001) == 0 && !(sOldObj[i].w[0] >> 12 & 1) && sOldObj[i].mine)
            return TRUE;
    return FALSE;
}

// The last screen's overlay sprites go: their slots hidden, their tile words empty again but those the new screen has too
static void OldObjDone(void)
{
    u32 i, k, n = sOldObjCount;
    vu16 *oam = (vu16 *)0x07000000;
    if (n == 0)
        return;
    sOldObjCount = 0;
    for (i = 0; i < n; i++)
    {
        u32 w0 = sOldObj[i].w[0], mine = sOldObj[i].mine;
        if (!mine || mine == 0xFFFFFFFF || (w0 >> 12 & 1))
            continue;
        if (w0 >> 15 & 1)
        {
            vu32 *vd = (vu32 *)(((w0 & 1) ? 0x06600000 : 0x06400000) + (w0 >> 16) * 4);
            if (*vd != sOldObj[i].w[1])
                continue;                              // (the new screen's, or the game's)
            // (both lists follow the same order: the new one's entry is looked for from where the last was)
            for (k = 0; k < sObjCopyCount && ((sObjCopies[k].w[0] ^ w0) & 0xFFFF8001) != 0; k++)
                ;
            if (k == sObjCopyCount)
                *vd = 0;
        }
        else if ((w0 >> 14 & 1) && mine >= 2)
        {
            // (its slot, unless the game took it since)
            vu16 *e = oam + ((w0 & 1 ? 128 : 0) + mine - 2) * 4;
            u32 w1 = sOldObj[i].w[1];
            if (e[2] == (u16)(w1 >> 9 & 1023 | (w0 >> 1 & 3) << 10 | (w1 >> 19 & 15) << 12))
                e[0] = 0x200;
        }
    }
}

static u32 sCopySum[8];      // (each tile copy as it was written, by its number: ObjCopyTiles)
static void ObjCopyTiles(void)
{
    u32 n, i, cp = 0;
    for (n = 0; n < sObjCopyCount; n++)
    {
        u32 w0 = sObjCopies[n].w[0], w1 = sObjCopies[n].w[1], eng = w0 & 1;
        if (w0 >> 12 & 1)                              // (a pixel patch of the copy before it: below)
            continue;
        if ((w0 >> 13 & 1) && !(w0 >> 14 & 3))         // (scanline colours: Scanlines)
            continue;
        if (w0 >> 15 & 1)
        {
            // Overlay tile data (w0 bit 15): one word of an overlay sprite's tiles (ObjCopies, bit 14) at OBJ VRAM
            // byte offset (w0 >> 16) * 4: pixels no palette row can give (a screen whose rows are all in use, the
            // trainer card's leader portraits) drawn by sprites of the theme's own, in the owner's colours. Written
            // where that word is free (zero) or already the theme's; zero again when the screen goes
            vu32 *vd = (vu32 *)((eng ? 0x06600000 : 0x06400000) + (w0 >> 16) * 4);
            if (!sObjCopies[n].mine && *vd != 0 && *vd != w1 && !OldObjHas(w0))
            {
                // (the game uses that word: the overlay sprite these words are for - the next bit 14 entry - is
                // not shown, it would show the game's tiles)
                u32 m;
                for (m = n + 1; m < sObjCopyCount && !((sObjCopies[m].w[0] >> 14 & 1) && !(sObjCopies[m].w[0] >> 12 & 1)
                                                        && !(sObjCopies[m].w[0] >> 15 & 1)); m++)
                    ;
                if (m < sObjCopyCount)
                    sObjCopies[m].mine = 0xFFFFFFFF;
                continue;
            }
            sObjCopies[n].mine = 1;
            if (*vd != w1)
                *vd = w1;
            continue;
        }
        if (w0 >> 14 & 1)                              // (an overlay sprite: ObjCopies; 0xFFFFFFFF: blocked)
        {
            if (!sObjCopies[n].mine)
                sObjCopies[n].mine = 1;
            continue;
        }
        if ((w1 >> 16 & 255) == 0)                     // (a palette move: no tiles to copy)
        {
            if (!sObjCopies[n].mine)                   // (2: a translucent rule's row is set, ObjCopies)
                sObjCopies[n].mine = 1;
            continue;
        }
        u32 src = w0 >> 16 & 1023, dst = w1 & 1023, cnt = w1 >> 16 & 255, from = w1 >> 24 & 15, to = w1 >> 28 & 15;
        u32 sh = 5 + (*(vu32 *)(eng ? 0x04001000 : 0x04000000) >> 20 & 3);
        vu32 *vs = (vu32 *)((eng ? 0x06600000 : 0x06400000) + (src << sh)), *vd = (vu32 *)((eng ? 0x06600000 : 0x06400000) + (dst << sh));
        BOOL ok = TRUE, fill = FALSE;
        u32 cn = cp < 8 ? cp++ : 7;
        if (!sObjCopies[n].mine)                       // (the copy's place: empty, else the game uses it)
            for (i = 0; i < cnt * 8 && ok; i++)
                ok = vd[i] == 0;
        if (!ok)
            continue;
        // the source's tiles change: the copy follows once they have held still for two looks (the game clears and
        // redraws a label's tiles now and then: a copy made in between blinked); mine = 1 | the pending sum << 1 |
        // the copied sum << 16
        {
            u32 h = 0, h16, m0 = sObjCopies[n].mine;
            for (i = 0; i < cnt * 8; i++)
                h = h * 31 + vs[i];
            h16 = (h ^ h >> 16) & 0xFFFF;
            if (m0 != 0 && h16 == m0 >> 16)
            {
                u32 c = 0;
                for (i = 0; i < cnt * 8; i += 4)
                    c += vd[i] + vd[i + 1] + vd[i + 2] + vd[i + 3];
                if (c == sCopySum[cn] || cn == 7)
                    continue;                          // (the copy is up to date)
                fill = TRUE;                           // (the game cleared a part of it - coming into a building, the
            }                                          // TALK button's corner was gone -: the empty words again)
            else
            if (m0 != 0 && (h16 & 0x7FFF) != (m0 >> 1 & 0x7FFF))
            {
                sObjCopies[n].mine = (m0 & 0xFFFF0000) | (h16 & 0x7FFF) << 1 | 1;
                continue;                              // (changed: wait for it to hold still)
            }
            sObjCopies[n].mine = h16 << 16 | (h16 & 0x7FFF) << 1 | 1;
        }
        u32 p = n + 1;                                 // (the pixel patches, sorted by word: one pass)
        for (i = 0; i < cnt * 8; i++)                  // (again every frame: the game animates the tiles)
        {
            u32 w = vs[i], m = 0, q;
            if (from != to)                            // (pixel copies remap nothing: from = to = 0)
            {
                for (q = 0; q < 8; q++)
                    if ((w >> (q * 4) & 15) == from)
                        m |= 15u << (q * 4);
                w = (w & ~m) | ((to * 0x11111111u) & m);
            }
            // pixel patches (w0 bit 12) following the copy: single pixels of the copy pointed at another entry - a
            // label's box that ends inside a tile the button's background also fills (Oak's Touch, the field menu's
            // CHECK): { w0 = 1 << 12 | engine | a second one << 13 (bit 30: there is one), w1 = word | pixel in the
            // word << 12 | entry << 16 }; sorted by word (tools/rh/amoled/learn.py), so one pass over them
            while (p < sObjCopyCount && (sObjCopies[p].w[0] >> 12 & 1))
            {
                u32 a = sObjCopies[p].w[1], b = sObjCopies[p].w[0] >> 13, hb = b >> 17 & 1;
                u32 last = hb ? (b & 1023) : (a & 1023);
                if ((a & 1023) > i)
                    break;                             // (the next patch is for a later word)
                if ((a & 1023) == i)
                {
                    q = a >> 12 & 7;
                    w = (w & ~(15u << (q * 4))) | (a >> 16 & 15) << (q * 4);
                }
                if (hb && (b & 1023) == i)
                {
                    q = b >> 10 & 7;
                    w = (w & ~(15u << (q * 4))) | (b >> 13 & 15) << (q * 4);
                }
                if (last > i)
                    break;                             // (its second patch is for a later word)
                p++;
            }
            if (vd[i] != w && (!fill || vd[i] == 0))
                vd[i] = w;
        }
        for (sCopySum[cn] = 0, i = 0; i < cnt * 8; i++)
            sCopySum[cn] += vd[i];
    }
}

// (a sprite patched in OAM: in the game's buffer the copy came from too - another copy of that buffer later in the
// frame, by a path without the hook, carries the patch: the field menu's CHECK label blinked every A icon step)
#define MIRROR(k_, e_) do { if (obuf != NULL && offset != 0xFFFFFFFF && (k_) * 8 >= offset && (k_) * 8 - offset < size)     { u16 *b_ = obuf + ((k_) * 8 - offset) / 2; b_[0] = (e_)[0]; b_[1] = (e_)[1]; b_[2] = (e_)[2]; } } while (0)
static u32 sNoSlot[2];      // (sFrame + 1: no parked sprite slot left this frame, per engine)
static u8 sSlotOwn[256];   // the overlay sprite (list index + 1) holding each sprite slot (both engines), 0 none
// An overlay sprite (list entry w0 bit 14): w0 = engine | priority << 1 | shape << 4 | size << 6 | y << 16, w1 = x |
// tile << 9 | palette row << 19. It takes a sprite slot the game leaves parked (hidden, or at y 192 off screen), from the
// last one down, kept while the game keeps it parked (mine = 2 + slot); written when a copy of the game's sprites
// (offset / size; 0xFFFFFFFF: RegTask's pass, all) wrote its slot
static void OverlayOne(u32 p, u32 offset, u32 size, u16 *obuf)
{
    u32 n = sObjOv[p];                                 // (p: its place in the overlay list)
    u32 w0 = sObjCopies[n].w[0], w1 = sObjCopies[n].w[1], eng = w0 & 1, s = sObjCopies[n].mine, k, a0, a1, a2;
    u32 lo = eng ? 128 : 0, hi = lo + 128;
    vu16 *oam = (vu16 *)0x07000000, *e;
    if (s == 0 || s == 0xFFFFFFFF)
        return;                                        // (its tiles' place is the game's: not shown)
    if (offset != 0xFFFFFFFF)
    {
        u32 a = offset / 8, b = (offset + size + 7) / 8;
        if (a > lo) lo = a;
        if (b < hi) hi = b;
    }
    if (s >= 2)
    {
        e = oam + (eng ? 128 : 0) * 4 + (s - 2) * 4;
        if ((e[0] & 0x300) != 0x200 && (e[0] & 255) != 192 && e[2] != (u16)(w1 >> 9 & 1023 | (w0 >> 1 & 3) << 10 | (w1 >> 19 & 15) << 12))
            s = sObjCopies[n].mine = 1;                // (the game uses that slot now: another one)
    }
    if (s < 2)
    {
        u32 k2, m;
        if (sNoSlot[eng] == sFrame + 1)
            return;                                    // (no parked slot found this frame: not looked for again)
        for (k2 = 128; k2-- > 0;)
        {
            e = oam + (eng ? 128 : 0) * 4 + k2 * 4;
            if ((e[0] & 0x300) != 0x200 && (e[0] & 255) != 192)
                continue;
            m = sSlotOwn[(eng ? 128 : 0) + k2];        // (the slot's overlay - checked: it may have moved on since)
            if (m == 0 || m > sObjOvCount || (sObjCopies[sObjOv[m - 1]].w[0] & 1) != eng
                || sObjCopies[sObjOv[m - 1]].mine != k2 + 2)
                break;
        }
        if (k2 >= 128)
        {
            sNoSlot[eng] = sFrame + 1;
            return;                                    // (no parked slot: the game uses all 128)
        }
        s = sObjCopies[n].mine = k2 + 2;
        sSlotOwn[(eng ? 128 : 0) + k2] = (u8)(p + 1);
        lo = 0, hi = 256;                              // (a new slot: written now, even outside this copy - else the
    }                                                  // sprite was missing for a frame: a trainer card pixel blinked)
    k = (eng ? 128 : 0) + s - 2;
    if (k < lo || k >= hi)
        return;                                        // (this copy didn't write that slot)
    a0 = (w0 >> 16 & 255) | (w0 >> 4 & 3) << 14;
    a1 = (w1 & 511) | (w0 >> 6 & 3) << 14;
    a2 = (w1 >> 9 & 1023) | (w0 >> 1 & 3) << 10 | (w1 >> 19 & 15) << 12;
    e = oam + k * 4;
    e[0] = (u16)a0;
    e[1] = (u16)a1;
    e[2] = (u16)a2;
    MIRROR(k, e);
}

static void ObjCopies(u32 offset, u32 size, u16 *obuf)
{
    u32 n, k;
    // (at most 16 times a frame: the overworld copies sprites hundreds of times a frame, the Mart lagged; the screen's
    // own sprite copies come in between, so not just once)
    static u32 sCalls;
    if (sObjCopyCount == 0)
        return;
    if (offset != 0xFFFFFFFF)          // (this frame's hooked copies, per engine: RegTask's pass skips those engines)
    {
        if (sHookFrame != sFrame)
            sHookFrame = sFrame, sHooked = 0;
        sHooked |= 1u << (offset >= 0x400);
    }
    if (offset != 0xFFFFFFFF)          // (a copy to the other screen's sprites than every copy's: nothing to do - the
    {                                  // overworld copies its sprites hundreds of times a frame, the field menu's
        u32 e = offset >= 0x400;       // label moves are the sub screen's; a mask made once: not a walk through
        if (!(sObjEngMask >> e & 1))   // the list for every copy, ~100 pixel patches made the overworld lag)
            return;
    }
    if (sObjDone != sFrame)
    {
        sObjDone = sFrame;
        sCalls = 0;
    }
    // (offset 0xFFFFFFFF: RegTask, every vertical blank; every copy of the game's sprites, each pass only over the
    // sprites that copy wrote: below)
    sCalls++;
    // (the game animates the tiles: the copy follows at the first 4 sprite copies of each frame - not at every one: the
    // bag copies its sprites many times a frame, the tile copies made it lag and drop button presses; not just the
    // first: the field menu animates its A icon after it, the CHECK label's copy blinked)
    // (the tile copies: in ThemeTask, the main loop - not here, inside the game's vertical-blank work: the save
    // prompt's band lost its first line)
    // the entries matched by their sprite's tile: one look at each slot the copy wrote, its tile against the mask
    for (u32 eg = 0; eg < 2 && sObjKeyCount != 0; eg++)
    {
        u32 lo = eg ? 128 : 0, hi = lo + 128, a_;
        vu16 *oam = (vu16 *)0x07000000;
        if (!(sObjEngMask >> eg & 1))
            continue;
        if (offset != 0xFFFFFFFF)
        {
            u32 a = offset / 8, b = (offset + size + 7) / 8;
            if (a > lo) lo = a;
            if (b < hi) hi = b;
        }
        else if (sHookFrame == sFrame && (sHooked >> eg & 1))
            continue;                  // (RegTask: that engine's sprites came through the hook this frame, done)
        for (k = lo; k < hi; k++)
        {
            vu16 *e = oam + k * 4;
            u32 t = e[2] & 1023;
            if (!(sObjTileMask[t >> 5] >> (t & 31) & 1) || (e[0] & 0x300) == 0x200)
                continue;
            for (a_ = 0; a_ < sObjKeyCount; a_++)
            {
                u32 m = sObjKey[a_], w0 = sObjCopies[m].w[0], w1 = sObjCopies[m].w[1];
                u32 pal = w0 >> 4 & 15, vf = w0 >> 8 & 1, src = w0 >> 16 & 1023, dst = w1 & 1023;
                if ((w0 & 1) != eg || !sObjCopies[m].mine)
                    continue;
                if ((w1 >> 16 & 255) == 0)     // (a palette move of one tile: to palette row dst; x: w1 bits 4-13)
                {
                    // (w0 bits 26-31, w1 bits 24-31: only while pixel n (10 bits) of the sprite has entry v (4 bits, 0: no
                    // condition): one Pokemon's icon, its pixel put there by a guarded tile patch - picture 72)
                    u32 x1 = w1 >> 4 & 1023, cd = w0 >> 26 | w1 >> 24 << 6;
                    if (cd >> 10 && (*(vu16 *)((eg ? 0x06600000 : 0x06400000)
                            + (src << (5 + (*(vu32 *)(eg ? 0x04001000 : 0x04000000) >> 20 & 3))) + (cd >> 1 & 510))
                            >> ((cd & 3) * 4) & 15) != cd >> 10)
                        continue;
                    if ((e[2] & 1023) == src && (e[2] >> 12) == pal && (x1 == 0 || (e[1] & 511) + 1 == x1)
                        && (!(w0 >> 10 & 1) || (e[1] >> 13 & 1) == vf))
                    {
                        e[2] = (u16)((e[2] & 0x0FFF) | (dst & 15) << 12);
                        MIRROR(k, e);
                    }
                }
                // (w1 bit 10: only sprites mirrored as bit 11 says; bits 12-15: only those at that 32-pixel column of their half
                // of the screen, + 1 - the bag's selected-item frame: the owner's edges differ left and right)
                else if ((e[2] & 1023) == src && (e[2] >> 12) == pal && (e[1] >> 13 & 1) == vf
                         && (!(w1 >> 10 & 1) || (e[1] >> 12 & 1) == (w1 >> 11 & 1))
                         && (!(w1 >> 12 & 15) || (e[1] >> 5 & 3) + 1 == (w1 >> 12 & 15)))
                {
                    e[2] = (u16)((e[2] & ~1023u) | dst);
                    MIRROR(k, e);
                }
            }
        }
    }
    // the overlay sprites: RegTask's pass all of them; a copy of the game's sprites only those in the slots it wrote
    // (the trainer card copies single sprites ~280 times a frame: a walk through the overlays for each made its flip
    // run at a third of its speed)
    if (offset == 0xFFFFFFFF)
    {
        for (k = 0; k < sObjOvCount; k++)
            OverlayOne(k, offset, size, obuf);
    }
    else if (sObjOvCount != 0)
    {
        u32 a = offset / 8, b = (offset + size + 7) / 8, m;
        if (b > 256)
            b = 256;
        for (k = a; k < b; k++)
            if ((m = sSlotOwn[k]) != 0 && m <= sObjOvCount && (sObjCopies[sObjOv[m - 1]].w[0] & 1) == (k >= 128)
                && sObjCopies[sObjOv[m - 1]].mine == k % 128 + 2)
                OverlayOne(m - 1, offset, size, obuf);
    }
    // (a copy of a few sprites: the walk below only when one of them has a palette row the entries act on - battles
    // copy single sprites ~500 times a frame)
    if (offset != 0xFFFFFFFF && sObjActCount != 0)
    {
        u32 a = offset / 8, b = (offset + size + 7) / 8, any = 0;
        vu16 *o = (vu16 *)0x07000000;
        if (b > 256)
            b = 256;
        for (k = a; k < b && !any; k++)
            if ((o[k * 4] & 0x300) != 0x200 && (sActPal[k >= 128] >> (o[k * 4 + 2] >> 12) & 1))
                any = 1;
        if (!any)
            return;
    }
    for (u32 a_ = 0; a_ < sObjActCount; a_++)
    {
        n = sObjAct[a_];
        if (offset == 0xFFFFFFFF && sHookFrame == sFrame && (sHooked >> (sObjCopies[n].w[0] & 1) & 1)
            && !(sObjCopies[n].w[0] >> 14 & 1))
            continue;                  // (RegTask: that engine's sprites came through the hook this frame, done;
                                       // overlay sprites again anyway - one slot each, a later copy without the hook
                                       // parked them: a portrait pixel blinked on the trainer card)
        u32 w0 = sObjCopies[n].w[0], eng = w0 & 1, pal = w0 >> 4 & 15, vf = w0 >> 8 & 1, src = w0 >> 16 & 1023;
        u32 dst = sObjCopies[n].w[1] & 1023, lo = eng ? 128 : 0, hi = lo + 128;
        vu16 *oam = (vu16 *)0x07000000;
        if (!sObjCopies[n].mine || (w0 >> 12 & 1) || (w0 >> 15 & 1) || ((w0 >> 13 & 1) && !(w0 >> 14 & 1)))
            continue;
        if (w0 >> 14 & 1)
            continue;                  // (overlay sprites: by slot, above)
        // (a copy of the game's sprites: only the sprites it wrote - offset / size in bytes, the sub screen's from
        // 0x400 - not the whole OAM: the Oak intro copies single sprites to the sub screen many times a frame, the
        // whole-OAM pass for every copy starved the game; RegTask's pass, offset 0xFFFFFFFF: all)
        if (offset != 0xFFFFFFFF)
        {
            u32 a = offset / 8, b = (offset + size + 7) / 8;
            if (a > lo)
                lo = a;
            if (b < hi)
                hi = b;
        }
        if (w0 >> 9 & 1)
        {
            // Translucent sprites (w0 bit 9): the game blends them over the screen's background (the Pokedex list's
            // seen-only Pokemon: pale over the Default theme's white cells, dark over the owner's black ones). Sprites
            // of palette row pal in translucent mode are drawn solid with row dst, which holds row pal's colours
            // blended as the game would over the Default background colour (w0 >> 16), with the game's own blend
            // weights: the owner's pale icon for any Pokemon, and row pal stays the game's for solid sprites.
            u32 base = eng ? 768 : 256, bg = w0 >> 16 & 0x7FFF, e, ch;
            u32 ab = *(vu16 *)(eng ? 0x04001052 : 0x04000052), eva = ab & 31, evb = ab >> 8 & 31;
            if (eva > 16) eva = 16;
            if (evb > 16) evb = 16;
            // (the blended row: when the screen appears, then once per frame, in the vertical blank - not after
            // every sprite copy: 15 buffer lookups each made the Pokedex lag)
            if ((sObjCopies[n].mine == 2 && offset != 0xFFFFFFFF) || (sObjCopies[n].w[1] >> 10 & 1))
                e = 16;                        // (w1 bit 10: row dst holds the owner's colours, index patches: the
            else                               // field menu's see-through registered-item panel, solid)
                e = 1, sObjCopies[n].mine = 2;
            for (; e < 16; e++)
            {
                u32 c = GetIndex(base + pal * 16 + e) & 0x7FFF, out = 0, old = GetIndex(base + dst * 16 + e);
                for (ch = 0; ch < 15; ch += 5)
                {
                    u32 v = ((c >> ch & 31) * eva + (bg >> ch & 31) * evb) >> 4;
                    out |= (v > 31 ? 31 : v) << ch;
                }
                if ((old & 0x7FFF) != out)
                    SetIndexKeepFade(base + dst * 16 + e, out, old);
            }
            for (k = lo; k < hi; k++)
            {
                vu16 *e2 = oam + k * 4;
                // (w1 bit 11: sprites of that row in any mode - the field menu's panel is drawn solid while a button
                // is pressed, the owner's colours still)
                if ((e2[0] & 0x300) != 0x200 && ((sObjCopies[n].w[1] >> 11 & 1) || (e2[0] >> 10 & 3) == 1) && (e2[2] >> 12) == pal)
                {
                    e2[0] = (u16)(e2[0] & ~0x0C00);
                    e2[2] = (u16)((e2[2] & 0x0FFF) | (dst & 15) << 12);
                    MIRROR(k, e2);
                }
            }
            continue;
        }
        if ((sObjCopies[n].w[1] >> 16 & 255) == 0)     // (a palette move: the sprite of that tile to palette dst)
        {
            u32 x1 = sObjCopies[n].w[1] >> 4 & 1023;   // (1 + the sprite's x, 0: any: sprites sharing tiles)
            for (k = lo; k < hi; k++)
            {
                vu16 *e = oam + k * 4;
                // (w0 bit 10: only sprites flipped as w0 bit 8 says - the Mart's selected-item frame, its bottom half
                // the top half upside down, the owner's bottom edge darker; bit 11: sprites of any tile)
                if ((e[0] & 0x300) != 0x200 && ((w0 >> 11 & 1) || (e[2] & 1023) == src) && (e[2] >> 12) == pal
                    && (x1 == 0 || (e[1] & 511) + 1 == x1) && (!(w0 >> 10 & 1) || (e[1] >> 13 & 1) == vf))
                {
                    e[2] = (u16)((e[2] & 0x0FFF) | (dst & 15) << 12);
                    MIRROR(k, e);
                }
            }
            continue;
        }
        for (k = lo; k < hi; k++)
        {
            vu16 *e = oam + k * 4;
            if ((e[0] & 0x300) != 0x200 && (e[2] & 1023) == src && (e[2] >> 12) == pal && (e[1] >> 13 & 1) == vf)
            {
                e[2] = (u16)((e[2] & ~1023u) | dst);
                MIRROR(k, e);
            }
        }
    }
}

// after the game copied sprites to OAM
static void ThemeOam_(u32 offset, u32 size, u16 *src)
{
    u32 i;
#if RH_TEST
    gRhScreenSig.callsNow++;           // (test tools: sprite copies a frame - RegTask keeps the last frame's)
    gRhScreenSig.bytes += size;
    if (gRhScreenSig.dbg & 4)
        return;
#endif
    RH_S0();
#if RH_TEST
    if (!(gRhScreenSig.dbg & 8))
#endif
    ObjCopies(offset, size, src);
    RH_S1(14);
#if RH_TEST
    if (gRhScreenSig.dbg & 16)
        return;
#endif
    // the register patches here too: the game's vertical-blank callback (which copies the sprites) may set its
    // registers after RegTask ran (the field menu's dimming blend came back every other frame)
    for (i = 0; i < sRegCount; i++)
        RegW(sRegs[i]);
    // the row rules too: colours the game writes every frame (Oak's boy / girl cards: the unselected card's frame)
    // reach palette RAM in its vertical-blank callback, after RegTask; the rule's colour and the game's alternated
    // (on the first 4 copies a frame: the game's palette copy into palette RAM may come after the first, then the
    // card frame's grey showed every other frame)
    // (the row rules: no longer here - the palette-copy hook (ThemePltt) applies them to each copy before it reaches
    // palette RAM; re-running them on up to 4 sprite copies a frame cost the field menu ~25 scanlines a frame)
    (void)sRuleFrame; (void)sRuleCalls;
    RH_S1(15);
}

// after the game copied colours into palette RAM: the colour rules on top (the game writes some colours every frame)
// The field menu opened with the cursor: the game's red in a button's row (entry 2; it loads the rows one by one, in the middle of
// the picture). That row and all that goes with it come in the next vertical blank (MenuOpens): the menu's page (picture 26) is only
// recognised a frame later. A button pressed on the closed menu gets the red too, but stays dark (picture 73): the pen is, or was
// just now, on the screen
static void MenuRed(u32 first, u32 cnt, u16 *src)
{
    u32 r, k;
    if (sPalMode || sLastSig != 0x79F74C11 || first + cnt <= 770 || first >= 880 || sFrame - sPenFrame < 30)
        return;
    for (r = 0; r < 7; r++)
        if (768 + r * 16 >= first && 784 + r * 16 <= first + cnt && (src[770 + r * 16 - first] & 0x7FFF) == 0x4A3C)
        {
            u16 *s = src + 768 + r * 16 - first;
            sMenuRed = r + 1;
            sMenuRow[0] = s[2];
            sMenuRow[1] = s[9];
            for (k = 0; k < 16; k++)
                s[k] = PAL[768 + r * 16 + k];
        }
}
static void ThemePltt_(u32 at, u32 size, u16 *src)
{
    sPalDirty = TRUE;
#if RH_TEST && !RH_TIMERS
    gRhScreenSig.t[12] = *(vu16 *)0x04000006 | (at >> 9) << 10 | sHoldTick << 16;   // VPROBE (the game's copies)
#endif
    // before the game's colours go into palette RAM (at: byte offset in palette RAM, src: the game's buffer): the row
    // rules applied to what is copied (a colour the game writes every frame - Oak's cards' frame - and the rule's
    // colour alternated when the rule ran around the copy)
    u32 n, j, e, k, first = at / 2, cnt = size / 2;
    // the index patches too: a colour the game loads again (its copy in the frame being drawn) carries the theme's
    // colour at once - put back by ThemeTask, it waited for the vertical blank (PalCommit): one frame of the game's
    // colour (the battle message box's two buttons blinked). Not over a fade under way (the copy isn't the unfaded
    // colour), not while ThemeTask changes the screen
    if (!sPalMode && sIndexUndo != NULL)
    {
        // (the game's buffer it copies from, looked up once: per colour, a screen's load - all its colours new - took 47
        // scanlines here, its maps came after them in the middle of the picture)
        static const u8 sBufFor[4] = { 0, 2, 1, 3 };
        u16 *un = NULL;
        u32 b = 0;
        for (n = 0; n < PG_MAX_BUFS; n++)
            if (sBufs[n].id == sBufFor[first >> 8 & 3] && src == (u16 *)sBufs[n].faded + (first & 255)
                && ((first & 255) + cnt) * 2 <= sBufs[n].size && BufLive(n))
            {
                un = (u16 *)sBufs[n].unfaded + (first & 255);
                b = n;
                break;
            }
        for (n = 0; n < sIndexCount; n++)
        {
            u32 idx = sIndexUndo[sIndexCount + n] >> 16 & 1023, want, c;
            if (idx < first || idx >= first + cnt)
                continue;
            c = src[idx - first];
            if (c & IDX_MARK)
                continue;                          // (the theme's already)
            if (un != NULL)
            {
                u32 u = un[idx - first];
                if (c == 0 && u == 0 && PalCleared(idx))
                    continue;
                want = IdxWantC(n, c);
                // (an entry the game has black, in a row that is fading: black in the faded copy is the fade's - the
                // battle bag's lines stood at full brightness for two frames before it faded in)
                if (u != c && !(u == want && c == (sIndexUndo[n] & 0x7FFF) && !(c == 0 && RowFading(b, idx & 255))))
                    continue;
                sIndexUndo[n] = idx << 16 | (c & 0x7FFF);
                sIndexUndo[2 * sIndexCount + n] = c & 0x7FFF;
                un[idx - first] = (u16)want;       // (the faded copy: src; palette RAM: the copy that follows)
                src[idx - first] = (u16)want;
                continue;
            }
            want = IdxWantC(n, c);
            // (or a load straight into palette RAM, no buffer: the theme's colour is there and the game loads the very
            // colour it replaced again - the field menu's buttons, all white for a frame when one was pressed)
            if (c == want || (c & IDX_MARK) || (c == 0 && PalHeldBlack(idx))
                || (GetBuf(idx, FALSE) != c && !(GetBuf(idx, FALSE) == want && c == (sIndexUndo[n] & 0x7FFF))))
                continue;
            sIndexUndo[n] = idx << 16 | (c & 0x7FFF);
            sIndexUndo[2 * sIndexCount + n] = c & 0x7FFF;
            SetIndexNow(idx, want);
            src[idx - first] = (u16)want;
        }
    }
    for (n = 0; n < sRuleCount; n++)
    {
        struct RowRule *r = &sRules[n];
        u32 blk = r->w[0] >> 16 & 3, key = r->w[0] >> 24 & 15, kc = r->w[1] & 0x7FFF, em = r->w[1] >> 16;
        for (j = 0; j < 16; j++)
        {
            u32 base = blk * 256 + j * 16;
            if (!(r->w[0] >> j & 1) || base + key < first || base + key >= first + cnt)
                continue;
            if ((src[base + key - first] & 0x7FFF) != kc)
                continue;
            for (e = 0, k = 0; e < 16; e++)
                if (em >> e & 1)
                {
                    if (base + e >= first && base + e < first + cnt)
                    {
                        if (!(src[base + e - first] & IDX_MARK))
                            r->save[j * 16 + e] = (u16)(src[base + e - first] | IDX_MARK);
                        src[base + e - first] = (u16)(r->col[k] | IDX_MARK);
                    }
                    k++;
                }
        }
    }
    MenuRed(first, cnt, src);
}

// what the resident part calls (the first thing in data/rh_theme.bin: rhtheme/linker.ld)
// the entry points, timed in test builds with RH_TIMERS (scanlines, VCOUNT: the lag tests say which part costs frames)
#if RH_TEST && defined(RH_TIMERS)
#define RH_T0() u32 t0_ = RH_TIMED ? *(vu16 *)0x04000006 : 0
#define RH_T1(i) do { if (RH_TIMED) { u32 t1_ = *(vu16 *)0x04000006; gRhScreenSig.t[i] += RH_LINES(t0_, t1_); } } while (0)
#else
#define RH_T0() do { } while (0)
#define RH_T1(i) do { } while (0)
#endif
static void ThemeTask(void *task, void *data) { sLoopDone = FALSE; sLoopWait = 0; RH_T0(); if (!sLateDone) ThemeTask_(task, data); sLateDone = FALSE; RH_T1(0); }
static void RegTask(void *task, void *data)
{
    // (every vertical blank: the game shows a message box and then loads for a few frames)
    BOOL mart = sPgShown != 0 && (sLastCfg == 0x54F4A043 || sLastCfg == 0xD0DB2015) && !sPalMode && RHCT_UiTheme() == RH_THEME_AMOLED;
    RH_T0();
    if (mart)
        MartFill();
    RegTask_(task, data);
    if (mart && sPgShown != 0 && (sLastCfg == 0x54F4A043 || sLastCfg == 0xD0DB2015))
        MartFill();
    RH_T1(1);
}
static void ThemeOam(u32 offset, u32 size, u16 *src) { RH_T0(); ThemeOam_(offset, size, src); RH_T1(2); }
static void ThemePltt(u32 at, u32 size, u16 *src) { RH_T0(); ThemePltt_(at, size, src); RH_T1(4); }
static void EarlyTask(void *task, void *data)
{
    // (which of the main loop's two calls: the queue's return address into it, 0x02000DF4 before the first wait, 0x02000E1A
    // before the last)
    register u32 *sp asm("sp");
    u32 k, last = 0;
    for (k = 0; k < 48 && last == 0; k++)
        last = sp[k] == 0x02000DF5 ? 1 : sp[k] == 0x02000E1B ? 2 : 0;
    RH_T0();
    EarlyTask_(task, data);
    RH_T1(3);
    sLoopDone = last != 1;
}
static void ThemeBg(void *bgl, u32 phase) { ThemeBg_(bgl, phase); }
// the game just copied (part of) a layer's map: the shown screen's patches on those cells at once - only when every one
// of them holds what the patch was learned from (else it is another screen's map: the next pass decides)
// Before the copy (RH_MAP_BEFORE) they go into the game's own buffer, so the copy brings them - in the middle of the
// picture two lines were drawn before they were in (the save prompt's POKeDEX label) - and out of it again after it.
static u32 sMapIn, sMapNest;        // (the patches in the buffer now, from sMapLo; copies the vertical blank does meanwhile)
static u32 sMapLo;
static void ThemeMap(u32 bg, const u16 *src, u32 offset, u32 size)
{
    BOOL before = size >> 31;
    size &= ~RH_MAP_BEFORE;
    if (before && sMapIn != 0)
    {
        sMapNest++;
        return;
    }
    if (!before && sMapNest != 0)
        sMapNest--;
    else if (!before && sMapIn != 0)
    {
        u32 k, b0 = ((*(vu16 *)((bg >= 4 ? 0x04001000 : 0x04000000) + 8 + 2 * (bg & 3)) >> 8 & 31) * 0x800 + offset
                     + (bg >= 4 ? 0x200000 : (*(vu32 *)0x04000000 >> 27 & 7) * 0x10000)) / 2;
        for (k = sMapLo; k < sMapLo + sMapIn; k++)
        {
            u16 *d = (u16 *)src + (PA(sPatch[k]) - b0);
            u32 m = PM(sPatch[k]);
            *d = (u16)((*d & ~m) | (((const u16 *)(sPatch + sPatchCount))[k] & m));
        }
        sMapIn = 0;
    }
    u32 io = bg >= 4 ? 0x04001000 : 0x04000000, base, lo = 0, hi = sPatchCount, i, pass;
    // (not the trainer card's: those are the faces of the badges, on the upper screen - black eyes as the card turned)
    if (!before && bg >= 4 && sObjOvCount != 0 && size >= 0x600 && sLastSig != 0xC4275D81 && sLastSig != 0x7DEE0E4E)
    {
        // (the game empties a layer of the lower screen: the page's overlay sprites go with it, not a frame later when
        // the next screen is recognised - the battle menu's arcs stayed on the bare background)
        for (i = 1; i < size / 2 && src[i] == src[0]; i++)
            ;
        if (i == size / 2)
            OverlaysHide();
    }
    // (the Mart puts its last message box up in the middle of a picture)
    if (!before && bg == 4 && sPgShown != 0 && (sLastCfg == 0x54F4A043 || sLastCfg == 0xD0DB2015) && !sPalMode)
        MartFill();
    if (hi == 0 || sPatchVal == NULL)
        return;
    base = ((*(vu16 *)(io + 8 + 2 * (bg & 3)) >> 8 & 31) * 0x800 + offset
         + (bg >= 4 ? 0x200000 : (*(vu32 *)io >> 27 & 7) * 0x10000)) / 2;
    while (lo < hi)
    {
        u32 mid = (lo + hi) / 2;
        if (PA(sPatch[mid]) < base)
            lo = mid + 1;
        else
            hi = mid;
    }
    for (pass = 0; pass < 2; pass++)
        for (i = lo; i < sPatchCount && PA(sPatch[i]) < base + size / 2; i++)
        {
            const u16 *f = (const u16 *)(sPatch + sPatchCount) + i;
            u32 m = PM(sPatch[i]);
            if (pass == 0)
            {
                if (((src[PA(sPatch[i]) - base] ^ f[0]) & m) != 0)
                    return;
            }
            else if (before)
            {
                u16 *d = (u16 *)src + (PA(sPatch[i]) - base);
                *d = (u16)((*d & ~m) | (f[sPatchCount] & m));
                sMapLo = lo;
                sMapIn = i + 1 - lo;
            }
            else
            {
                vu16 *b = PW(sPatch[i]);
                *b = (u16)((*b & ~m) | (f[sPatchCount] & m));
                sPatchVal[i] = *b;
                sPatch[i] = PatchOwn(sPatch[i], m);
            }
        }
}

__attribute__((section(".rhtb_header"), used))
const struct RhThemeBlob gRhThemeBlobHeader = { RHTB_MAGIC, ThemePalette, ThemeRead, ThemeOam, ThemePltt, ThemeBg, ThemeMap,
                                                    &sObjCopyCount, &sRegCount, sSlotOwn, sObjTileMask, sActPal, OverlaysHide, &sRegs, &sOffLate };
