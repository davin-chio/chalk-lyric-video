# Visual Style — Chalkboard Lyric Video

## Board

- Background is a dark school blackboard, base RGB (24, 28, 25), with fine grain noise, a soft vignette, faint erased chalk smudges, and a thin wooden frame. Never use a pure black void and never use neon gradients.
- The song title is written in white chalk at the top during the first second, with the artist name below it in yellow at about 60 percent of the title size.
- At most 3 lyric lines are on the board at once. A new board starts with a 0.35 second eraser fade.

## Chalk colors

- white (245, 242, 232) for titles and neutral lines
- yellow (255, 224, 102)
- pink (255, 159, 178)
- sky (142, 208, 255)
- mint (155, 242, 192)
- peach (255, 195, 143)
- lavender (211, 184, 255)

- Give each line one color. Use at least 4 different colors across a video and never use the same color on 3 lines in a row.
- Keep white for at most half of the lines so the board stays colorful.

## Words

- Words appear exactly at their sung start time with a 0.13 second write-in.
- The word being sung gets full brightness plus a hand drawn squiggle underline in its own color.
- Words already sung stay on the board slightly dimmed until the board changes.
- Keep one line under 42 characters so it fits the board width at the default font size.

## Doodles

- Allowed doodles are music_note, star, heart, arrow, spiral, flower, and sun, drawn progressively in the line color at the right side of the line.
- Put a doodle on at least 40 percent of lines. Match the doodle to the lyric meaning when one fits, such as a heart for a love line or a music note for a hook line.
- Never place a doodle where it overlaps text. The renderer only draws one when the line leaves the right side of the board free.

## Font

- Default font is Caveat Bold at /home/hatch/workspace/tools/fonts/Caveat-Bold.ttf, a free handwriting font from Google Fonts.
- If that file is missing, download Caveat from the Google Fonts GitHub repository before rendering and record the path in project.json.
