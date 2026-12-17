; Voice subtitle engine (docs/re/voice.md). Assembled by tools/subs.py, which also writes subs_defs.inc, font.bin,
; bpe.bin, sounds.bin and tracks.bin into the same folder (build/<stem>/subs).
;
; Resident at 0x801FCF90: above the largest g01 overlay, below the stack. The EXE is grown by one block loaded at
; 0x80072000 (BSS); `boot` there copies the resident part up and runs the game's own entry point, which then clears BSS.
;
; Hooks (one jal each, patched by tools/subs.py):
;   EXE  8001BEA8  flip, end of every main-loop frame, GPU idle  -> tick
;   EXE  8004FB18  a sound is queued: its bank is loaded          -> on_sound
;   EXE  8004FB04  the same for the second queue                 -> on_later
;   MOVI 800DD3C8  StGetNext(&addr, &header)                     -> on_frame
;
; Text: 0 = end, 0x0A = new line, 0x01-0x07 = colour of this line, 0x1E-0x7F = glyphs, 0x80-0xFF = byte pairs.
; Cue record: u16 a, u16 b, u8 size of the whole record, text. Movie and XA cues: a, b = start and end in 1/15 s
; (a movie frame); a list ends with a = 0xFFFF. Sound records: a = bank << 8 | tone, b = length in 1/15 s, a = 0 ends
; the list, size 5 (no text) = same line as the next record.

.psx
.include "subs_defs.inc"        ; MOVIE_DIR, RESIDENT, RESIDENT_END, ENTRY

; game routines
VSync       equ 0x8005905C      ; (-1) = frame count
DrawSync    equ 0x8005E4F8
LoadImage   equ 0x8005E7A4
MoveImage   equ 0x8005E864
StGetNext   equ 0x8005D2AC
SoundQueue  equ 0x8004FC08      ; a0 = tone << 8 | bank slot: play it this frame
SoundLater  equ 0x8004FBC8      ; the same for the second queue
Flip        equ 0x8001C920
PacketAlloc equ 0x8001CA84
; game variables
FrameBuf    equ 0x8007D80C      ; -> current buffer: ordering table of 36 at +0x78, drawn from entry 0 up
OT_LAST     equ (0x78 + 35 * 4)
OT_END      equ 0x80070814      ; libgpu's end packet, linked behind the last entry
XaState     equ 0x80066F74      ; 0 stopped, 1 playing, 2 paused
XaTrack     equ 0x80089B5C      ; -> entry of the track table
BankSlots   equ 0x80098BE0      ; number of the sample bank in each of the 4 slots
BANK_SELECT equ 0x1B            ; in slot 2 on the character select
MoviName    equ 0x800DAB1C
MOVI_MAGIC  equ 0x49564F4D

; VRAM: 576-639, 256-288, unused in every scene
TEX_X       equ 576
TEX_Y       equ 256
CLUT_Y      equ (TEX_Y + 32)
TPAGE       equ (0xE1000400 | (TEX_X / 64) | 0x10)
CLUT        equ ((CLUT_Y << 6) | (TEX_X >> 4))
ROWS        equ 15              ; texture rows per line: 13 of the font and the outline
FONT_ROWS   equ 13
FIRST       equ 0x1E

SRC_NONE    equ 0
SRC_MOVIE   equ 1
SRC_XA      equ 2
SRC_SOUND   equ 3

WHITE       equ 0x64808080

; offsets in vars
MvFrame     equ 0
MvSeen      equ 4
XaTime      equ 8
Now         equ 12
Until       equ 16
Cur         equ 20
SndNew      equ 24
MvId        equ 28
MvNew       equ 29
SndLen      equ 30
Src         equ 31
Lines       equ 32
EndChar     equ 33
LineCol     equ 36              ; two lines: colour, width
LineW       equ 40
XaCur       equ 52              ; the track XaTime belongs to
Under       equ 56              ; frames the strip under the text must still be put back
VARS_SIZE   equ 60

; The biography page paints its background once and the character's name over our text: while a movie plays there, a
; strip under the text is copied to free VRAM before the first frame and put back every frame (plain text, no box:
; the skill's subtitle rule) and once more after the last.
BIO_MOVIES  equ 14              ; movies 0-13 play on that page
BOTTOM      equ 221             ; y under the last line; the screen's row 0 is y 16
BIO_BOTTOM  equ 237             ; on the page: one line under the name plate (screen rows 203-223 are free)
STRIP_H     equ (ROWS + 4)
STRIP_Y     equ (BIO_BOTTOM + 2 - 16 - STRIP_H)
SAVE_XY     equ (384 | (296 << 16))     ; empty while MOVI is loaded

.create "resident.bin", RESIDENT

; ---------------------------------------------------------------- hooks
on_frame:
    addiu   sp, sp, -0x18
    sw      ra, 0x10(sp)
    jal     StGetNext
    sw      a1, 0x14(sp)
    bnez    v0, @@none
    lw      a1, 0x14(sp)
    nop
    lw      a1, 0(a1)           ; frame header
    lw      v1, 0x5C(s7)        ; movie number
    lw      a1, 8(a1)           ; frame number
    la      a0, vars
    sb      v1, MvId(a0)
    sw      a1, MvFrame(a0)
    li      v1, 1
    sb      v1, MvNew(a0)
@@none:
    lw      ra, 0x10(sp)
    nop
    jr      ra
    addiu   sp, sp, 0x18

on_later:
    li      t7, SoundLater
    j       voice
    nop
on_sound:
    li      t7, SoundQueue
voice:
    andi    t0, a0, 3           ; key: the bank that slot holds now, tone
    lui     t1, hi(BankSlots)
    addu    t1, t1, t0
    lbu     t6, lo(BankSlots)(t1)
    srl     t0, a0, 8
    sll     t6, t6, 8
    or      t6, t6, t0
    la      t0, sounds
@@next:
    lbu     t1, 0(t0)
    lbu     t2, 1(t0)
    lbu     t3, 4(t0)
    sll     t2, t2, 8
    or      t1, t1, t2
    beqz    t1, @@out
    nop
    bne     t1, t6, @@next
    addu    t0, t0, t3
    subu    t0, t0, t3          ; found: back to its own record
    la      t1, vars
    lbu     t2, 2(t0)           ; length of this sample, whichever record has the text
    li      t4, 5
    sb      t2, SndLen(t1)
@@shared:
    lbu     t3, 4(t0)
    nop
    beq     t3, t4, @@shared
    addu    t0, t0, t3
    subu    t0, t0, t3
    sw      t0, SndNew(t1)
@@out:
    jr      t7
    nop

; ---------------------------------------------------------------- every frame
tick:
    addiu   sp, sp, -0x28
    sw      ra, 0x20(sp)
    sw      s0, 0x10(sp)
    sw      s1, 0x14(sp)
    sw      s2, 0x18(sp)
    sw      s3, 0x1C(sp)
    jal     VSync
    li      a0, -1
    la      s0, vars
    lw      t0, Now(s0)
    move    s1, v0
    sw      v0, Now(s0)
    subu    s2, v0, t0          ; frames since the last tick

    ; a movie frame came in: its number is the clock
    lbu     t0, MvNew(s0)
    lbu     t1, MvId(s0)
    beqz    t0, @@no_movie
    sb      zero, MvNew(s0)
    sw      s1, MvSeen(s0)
    la      t0, MOVIE_DIR
    sll     t1, t1, 2
    addu    t0, t0, t1
    lw      a0, 0(t0)
    lw      a1, MvFrame(s0)
    j       @@script
    li      a2, SRC_MOVIE

@@no_movie:
    lbu     t0, Src(s0)
    li      t1, SRC_MOVIE
    bne     t0, t1, @@xa
    lw      t0, MvSeen(s0)
    nop
    subu    t0, s1, t0
    sltiu   t0, t0, 16
    bnez    t0, @@draw          ; between two frames of a movie (4 ticks), or it just stopped
    nop
    jal     clear
    nop

    ; an XA track: count while it plays, hold while paused
@@xa:
    lui     t0, hi(XaState)
    lbu     t0, lo(XaState)(t0)
    lw      a1, XaTime(s0)
    bnez    t0, @@xa_on
    li      t1, 1
    sw      zero, XaTime(s0)
    lbu     t0, Src(s0)
    li      t1, SRC_XA
    bne     t0, t1, @@sound
    nop
    jal     clear
    nop
    j       @@sound
    nop
@@xa_on:
    lui     t2, hi(XaTrack)
    lw      t2, lo(XaTrack)(t2)
    lw      t3, XaCur(s0)
    nop
    beq     t2, t3, @@xa_same
    sw      t2, XaCur(s0)
    move    a1, zero            ; another track, without a tick while stopped
    sw      zero, XaTime(s0)
@@xa_same:
    bne     t0, t1, @@xa_find
    nop
    bnez    a1, @@xa_step
    nop
    move    s2, t1              ; the track just started: the game blocked while the drive was seeking
@@xa_step:
    addu    a1, a1, s2
    sw      a1, XaTime(s0)
@@xa_find:
    lui     t0, hi(XaTrack)
    lw      t0, lo(XaTrack)(t0)
    la      t1, tracks
@@track:
    lw      t2, 0(t1)
    lw      a0, 4(t1)
    beqz    t2, @@xa_silent
    nop
    bne     t2, t0, @@track
    addiu   t1, t1, 8
    la      t1, RESIDENT
    sltu    t1, a0, t1
    beqz    t1, @@xa_go         ; a script in this block, else it is in MOVI: only while MOVI is loaded
    lui     t1, hi(MoviName)
    lw      t1, lo(MoviName)(t1)
    li      t2, MOVI_MAGIC
    beq     t1, t2, @@xa_go
    nop
@@xa_silent:                    ; a track without a script: nothing of the last one may stay
    lbu     t0, Src(s0)
    li      t1, SRC_XA
    bne     t0, t1, @@sound
    nop
    jal     clear
    nop
    j       @@sound
    nop
@@xa_go:
    srl     a1, a1, 2
    li      a2, SRC_XA

    ; a0 = cue list, a1 = time, a2 = source: show the cue that covers the time
@@script:
    beqz    a0, @@sound
    li      t9, 0xFFFF
@@cue:
    lbu     t0, 0(a0)
    lbu     t1, 1(a0)
    lbu     t2, 2(a0)
    lbu     t3, 3(a0)
    sll     t1, t1, 8
    or      t0, t0, t1
    beq     t0, t9, @@no_cue
    sll     t3, t3, 8
    or      t2, t2, t3
    sltu    t0, a1, t0
    bnez    t0, @@no_cue        ; sorted: the next cue is still ahead
    sltu    t2, a1, t2
    bnez    t2, @@have
    lbu     t3, 4(a0)
    nop
    j       @@cue
    addu    a0, a0, t3
@@no_cue:
    move    a0, zero
@@have:
    li      t0, SRC_MOVIE
    bne     a2, t0, @@show
    lbu     t0, MvId(s0)
    lbu     t1, Under(s0)
    sltiu   t0, t0, BIO_MOVIES
    beqz    t0, @@show
    li      t0, 3
    bnez    t1, @@show          ; else both buffers show the page itself: save the strip
    sb      t0, Under(s0)
    move    s3, a0
    la      a0, strip
    li      a1, SAVE_XY & 0xFFFF
    jal     MoveImage
    li      a2, SAVE_XY >> 16
    move    a0, s3
    li      a2, SRC_MOVIE
@@show:
    lw      t0, Cur(s0)
    sb      a2, Src(s0)
    beq     t0, a0, @@draw
    sw      a0, Cur(s0)
    beqz    a0, @@blank
    nop
    jal     render
    addiu   a0, a0, 5
    j       @@draw
    nop
@@blank:
    j       @@draw
    sb      zero, Lines(s0)

    ; a spoken sound sample
@@sound:
    lw      a0, SndNew(s0)
    lbu     t1, SndLen(s0)
    beqz    a0, @@sound_end
    sw      zero, SndNew(s0)
    sll     t1, t1, 2
    addu    t1, t1, s1
    sw      t1, Until(s0)
    li      t1, SRC_SOUND
    sb      t1, Src(s0)
    sw      a0, Cur(s0)
    jal     render
    addiu   a0, a0, 5
    j       @@draw
    nop
@@sound_end:
    lbu     t0, Src(s0)
    li      t1, SRC_SOUND
    bne     t0, t1, @@draw
    lw      t0, Until(s0)
    nop
    subu    t0, s1, t0
    bltz    t0, @@draw
    nop
    jal     clear
    nop

@@draw:
    lbu     t0, Under(s0)
    lbu     t1, Src(s0)
    beqz    t0, @@line
    move    s3, zero
    li      t2, SRC_MOVIE
    beq     t1, t2, @@bar
    addiu   t0, t0, -1
    sb      t0, Under(s0)       ; the movie is over: put the strip back, under everything the page draws
    jal     PacketAlloc
    li      a0, 20
    lui     t0, hi(FrameBuf)
    lw      t0, lo(FrameBuf)(t0)
    li      t9, 0x00FFFFFF
    lw      t1, 0x78(t0)        ; first packet of entry 0
    and     t3, v0, t9
    and     t2, t1, t9
    lui     t4, 0x0400
    or      t2, t2, t4
    sw      t2, 0(v0)
    lui     t4, 0xFF00
    and     t1, t1, t4
    or      t1, t1, t3
    sw      t1, 0x78(t0)
    lui     t1, 0x8000          ; copy VRAM to VRAM
    sw      t1, 4(v0)
    li      t1, SAVE_XY
    sw      t1, 8(v0)
    lhu     t1, 2(t0)           ; this buffer's top row
    nop
    addiu   t1, t1, STRIP_Y
    sll     t1, t1, 16
    sw      t1, 12(v0)
    li      t1, 320 | (STRIP_H << 16)
    sw      t1, 16(v0)
    j       @@line
    nop
@@bar:                          ; the saved page strip, over everything the page draws: wipes the last frame's text
    jal     PacketAlloc
    li      a0, 20
    lui     t0, hi(FrameBuf)
    lw      t0, lo(FrameBuf)(t0)
    lui     t1, 0x8000          ; copy VRAM to VRAM
    sw      t1, 4(v0)
    li      t1, SAVE_XY
    sw      t1, 8(v0)
    lhu     t1, 2(t0)           ; this buffer's top row
    nop
    addiu   t1, t1, STRIP_Y
    sll     t1, t1, 16
    sw      t1, 12(v0)
    li      t1, 320 | (STRIP_H << 16)
    sw      t1, 16(v0)
    jal     append
    lui     a1, 0x0400

@@line:
    lbu     t0, Lines(s0)
    nop
    sltu    t0, s3, t0
    beqz    t0, @@done
    nop
    jal     PacketAlloc
    li      a0, 24
    li      t1, TPAGE
    sw      t1, 4(v0)
    sll     t2, s3, 3
    addu    t2, t2, s0          ; this line's colour and width
    lw      t1, LineCol(t2)
    lw      t3, LineW(t2)
    sw      t1, 8(v0)
    li      t1, ROWS << 16
    or      t1, t1, t3
    sw      t1, 20(v0)
    srl     t3, t3, 1
    lbu     t4, Lines(s0)
    lbu     t5, Src(s0)
    subu    t7, t4, s3          ; y: the last line ends at the source's bottom
    sll     t6, t7, 4
    subu    t7, t6, t7
    la      t6, bottoms
    addu    t6, t6, t5
    lbu     t6, 0(t6)
    li      t0, SRC_MOVIE
    bne     t5, t0, @@not_page
    lbu     t0, Under(s0)       ; set while a biography movie plays on its page
    nop
    beqz    t0, @@bottom
    nop
    j       @@bottom
    li      t6, BIO_BOTTOM
@@not_page:
    li      t0, SRC_SOUND
    bne     t5, t0, @@bottom
    lui     t0, hi(BankSlots + 2)
    lbu     t0, lo(BankSlots + 2)(t0)
    li      t1, BANK_SELECT
    bne     t0, t1, @@bottom
    nop
    addiu   t6, t6, 10          ; character select: clear of the style panel
@@bottom:
    li      t1, 160
    subu    t1, t1, t3          ; x: centred
    subu    t6, t6, t7
    sll     t6, t6, 16
    or      t1, t1, t6
    sw      t1, 12(v0)
    li      t1, CLUT << 16
    sll     t3, s3, 12          ; v = line * 16
    or      t1, t1, t3
    sw      t1, 16(v0)
    jal     append
    lui     a1, 0x0500
    j       @@line
    addiu   s3, s3, 1
@@done:
    lw      ra, 0x20(sp)
    lw      s3, 0x1C(sp)
    lw      s2, 0x18(sp)
    lw      s1, 0x14(sp)
    lw      s0, 0x10(sp)
    j       Flip
    addiu   sp, sp, 0x28

; v0 = packet, a1 = its size in words << 24: link it behind everything, the game's own packets in the last entry too
append:
    lui     t0, hi(FrameBuf)
    lw      t0, lo(FrameBuf)(t0)
    li      t9, 0x00FFFFFF
    li      t3, OT_END & 0x00FFFFFF
    lui     t4, 0x8000
    addiu   t0, t0, OT_LAST
@@next:
    lw      t1, 0(t0)
    nop
    and     t2, t1, t9
    beq     t2, t3, @@tail
    nop
    beq     t2, t9, @@tail
    nop
    j       @@next
    or      t0, t2, t4
@@tail:
    or      t2, t2, a1
    sw      t2, 0(v0)
    srl     t1, t1, 24
    sll     t1, t1, 24
    and     t2, v0, t9
    or      t1, t1, t2
    jr      ra
    sw      t1, 0(t0)

clear:
    sb      zero, Lines(s0)
    sb      zero, Src(s0)
    jr      ra
    sw      zero, Cur(s0)

; ---------------------------------------------------------------- text -> VRAM
; a0 = text. Each line: 1-bit rows on the stack, then outlined 4-bit pixels, then LoadImage.
; (equ pastes text: every expression needs its own parentheses)
BITS        equ 0x20            ; 17 rows x 32 bytes; glyph rows go to 2-14
PIXELS      equ (BITS + 17 * 32)        ; ROWS x 128 bytes
PAIRS       equ (PIXELS + ROWS * 128)   ; pending second halves of byte pairs
RECT        equ 0x10
FRAME       equ (PAIRS + 32 + 32)

render:
    addiu   sp, sp, -FRAME
    sw      ra, FRAME-4(sp)
    sw      s0, FRAME-8(sp)
    sw      s1, FRAME-12(sp)
    sw      s2, FRAME-16(sp)
    sw      s3, FRAME-20(sp)
    sw      s4, FRAME-24(sp)
    move    s1, a0              ; text
    addiu   s2, sp, PAIRS       ; top of the pending bytes
    move    s3, zero            ; line
    la      s0, vars
    li      t0, TEX_X | (CLUT_Y << 16)
    sw      t0, RECT(sp)
    li      t0, 16 | (1 << 16)
    sw      t0, RECT+4(sp)
    la      a1, palette
    jal     LoadImage
    addiu   a0, sp, RECT
@@line:
    li      t0, WHITE
    sll     t1, s3, 3
    addu    t1, t1, s0
    sw      t0, LineCol(t1)
    addiu   t0, sp, BITS
    addiu   t1, t0, 17 * 32
@@zero:
    sw      zero, 0(t0)
    addiu   t0, t0, 4
    bne     t0, t1, @@zero
    nop
    li      s4, 1               ; x
@@char:
    addiu   t0, sp, PAIRS
    beq     s2, t0, @@read
    nop
    addiu   s2, s2, -1
    j       @@got
    lbu     v0, 0(s2)
@@read:
    lbu     v0, 0(s1)
    addiu   s1, s1, 1
@@got:
    nop
    sltiu   t0, v0, 0x80
    bnez    t0, @@single
    sll     t0, v0, 1
    la      t1, bpe - 0x100
    addu    t1, t1, t0
    lbu     t2, 1(t1)
    lbu     v0, 0(t1)
    sb      t2, 0(s2)
    j       @@got
    addiu   s2, s2, 1
@@single:
    sltiu   t0, v0, FIRST
    beqz    t0, @@glyph
    li      t1, 0x0A
    beqz    v0, @@flush
    nop
    beq     v0, t1, @@flush
    sll     t0, v0, 2           ; colour of this line
    la      t1, colours - 4
    addu    t1, t1, t0
    lw      t0, 0(t1)
    sll     t1, s3, 3
    addu    t1, t1, s0
    j       @@char
    sw      t0, LineCol(t1)

@@glyph:
    addiu   v0, v0, -FIRST
    sll     t0, v0, 3           ; x 13
    sll     t1, v0, 2
    addu    t0, t0, t1
    addu    t0, t0, v0
    la      t1, font
    addu    t0, t0, t1          ; glyph rows: bits 7-2 pixels; bits 1-0 of rows 0 and 1 = width
    lbu     t1, 0(t0)
    lbu     t2, 1(t0)
    andi    t1, t1, 3
    andi    t2, t2, 3
    sll     t2, t2, 2
    or      t9, t1, t2          ; width
    srl     t1, s4, 5
    sll     t1, t1, 2
    addiu   t2, sp, BITS + 64
    addu    t1, t1, t2          ; first word
    andi    t3, s4, 31          ; shift
    li      t4, FONT_ROWS
@@row:
    lbu     t5, 0(t0)
    addiu   t0, t0, 1
    andi    t5, t5, 0xFC
    sll     t5, t5, 24
    srlv    t6, t5, t3
    lw      t7, 0(t1)
    li      t8, 32
    or      t7, t7, t6
    sw      t7, 0(t1)
    subu    t8, t8, t3
    beqz    t3, @@next_row      ; a shift by 32 is a shift by 0
    sllv    t6, t5, t8
    lw      t7, 4(t1)
    nop
    or      t7, t7, t6
    sw      t7, 4(t1)
@@next_row:
    addiu   t4, t4, -1
    bnez    t4, @@row
    addiu   t1, t1, 32
    addu    s4, s4, t9
    j       @@char
    addiu   s4, s4, 1

@@flush:
    sb      v0, EndChar(s0)
    sll     t1, s3, 3
    addu    t1, t1, s0
    sw      s4, LineW(t1)
    ; outline: a pixel next to a stroke pixel, in any of the 8 directions
    addiu   t0, sp, BITS + 32
    addiu   t1, sp, PIXELS
    li      a2, ROWS
@@orow:
    li      a3, 8
    move    t8, zero            ; the word to the left
@@oword:
    lw      t2, -32(t0)
    lw      t3, 0(t0)           ; stroke
    lw      t4, 32(t0)
    or      t2, t2, t3
    or      t2, t2, t4          ; the column of three rows
    move    t5, zero
    li      t6, 1
    beq     a3, t6, @@last      ; the last word has no word to its right
    nop
    lw      t5, -28(t0)
    lw      t6, 4(t0)
    lw      t7, 36(t0)
    or      t5, t5, t6
    or      t5, t5, t7
@@last:
    srl     t5, t5, 31
    sll     t6, t2, 1
    or      t5, t5, t6
    srl     t6, t2, 1
    or      t5, t5, t6
    sll     t6, t8, 31
    or      t5, t5, t6
    or      t5, t5, t2          ; stroke and outline
    move    t8, t2
    li      t9, 4
@@quad:                         ; 8 pixels = one word, the leftmost in the low nibble
    li      t7, 8
    move    t6, zero
@@pixel:
    srl     t6, t6, 4
    bgez    t3, @@not_stroke
    lui     t4, 0x1000
    j       @@put
    or      t6, t6, t4
@@not_stroke:
    bgez    t5, @@put
    lui     t4, 0x2000
    or      t6, t6, t4
@@put:
    sll     t3, t3, 1
    addiu   t7, t7, -1
    bnez    t7, @@pixel
    sll     t5, t5, 1
    sw      t6, 0(t1)
    addiu   t9, t9, -1
    bnez    t9, @@quad
    addiu   t1, t1, 4
    addiu   a3, a3, -1
    bnez    a3, @@oword
    addiu   t0, t0, 4
    addiu   a2, a2, -1
    bnez    a2, @@orow
    nop
    li      t0, TEX_X | (TEX_Y << 16)
    sll     t1, s3, 20          ; y + line * 16
    addu    t0, t0, t1
    sw      t0, RECT(sp)
    li      t0, 64 | (ROWS << 16)
    sw      t0, RECT+4(sp)
    addiu   a0, sp, RECT
    jal     LoadImage
    addiu   a1, sp, PIXELS
    jal     DrawSync            ; the pixels are on the stack
    move    a0, zero
    addiu   s3, s3, 1
    lbu     t0, EndChar(s0)
    sltiu   t1, s3, 2
    beqz    t0, @@end
    nop
    bnez    t1, @@line
    nop
@@end:
    sb      s3, Lines(s0)
    lw      ra, FRAME-4(sp)
    lw      s0, FRAME-8(sp)
    lw      s1, FRAME-12(sp)
    lw      s2, FRAME-16(sp)
    lw      s3, FRAME-20(sp)
    lw      s4, FRAME-24(sp)
    jr      ra
    addiu   sp, sp, FRAME

; ---------------------------------------------------------------- data
.align 4
colours:                        ; codes 1-2: sprite command, then blue, green, red (0x80 = as drawn)
    .word   0x64407880          ; 1 warm yellow: Akari
    .word   0x64808058          ; 2 pale blue: the narrator, a second speaker
palette:
    .halfword 0, 0x7FFF, 0x8000, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
bottoms:                        ; y under the last line, by source: none, movie, XA, sound
    .byte   0, BOTTOM, BOTTOM, BOTTOM
.align 4
strip:
    .halfword 0, STRIP_Y, 320, STRIP_H
tracks:
    .incbin "tracks.bin"
.align 4
vars:
    .fill   VARS_SIZE, 0
bpe:
    .incbin "bpe.bin"
font:
    .incbin "font.bin"
sounds:
    .incbin "sounds.bin"
.align 4
block_end:
.if block_end > RESIDENT_END
    .error "subtitle engine: the resident block is too big"
.endif
.close

; ---------------------------------------------------------------- the block the EXE is grown by
.create "boot.bin", 0x80072000
boot:
    la      t0, image
    la      t1, RESIDENT
    la      t2, block_end
@@copy:
    lw      t3, 0(t0)
    addiu   t0, t0, 4
    sw      t3, 0(t1)
    addiu   t1, t1, 4
    bne     t1, t2, @@copy
    nop
    j       ENTRY
    nop
.align 4
image:                          ; tools/subs.py appends resident.bin here
.close
