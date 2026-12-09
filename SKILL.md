# Chalkboard Lyric Video

## Plan the video

- Read `references/production-lessons.md` and `references/visual-style.md` before starting any new song.

- Create one project folder per song under `~/workspace/lyric-projects/` and copy `templates/project.template.json` into it as a starting point for the project file.

- Default to a 32 to 40 second iconic chorus or climax cut unless the user asks for a different part or duration.

- Keep the sung lyrics in their original language, verbatim and in order. Never translate, paraphrase, or reorder words.

## Fetch the lyrics and audio

- Fetch the official lyrics with `python3 ~/workspace/custom-skills/chalk_lyric_video/scripts/fetch_lyrics.py --artist "<artist>" --track "<title>" --out <project>/assets/official_lyrics.txt` and check the printed track match before trusting it.

- Download the official audio with `yt-dlp` from the artist channel and report its duration. If the official video is blocked by a bot check, use a lyric upload that carries the same studio recording, verify its duration and lyric timeline against LRCLIB, and tell the user about the substitution.

- Cut the chosen window with FFmpeg into `assets/edit.wav` and a 16 kHz mono copy at `assets/edit_16k.wav`, then save the window lines of the official lyrics to `assets/window_lyrics.txt`.

- Align word timings with `python3 ~/workspace/custom-skills/chalk_lyric_video/scripts/transcribe_lyrics.py --audio <project>/assets/edit_16k.wav --lyrics <project>/assets/window_lyrics.txt --out <project>/assets/word_timings.json`, using the small model default.

## Build the project file

- Write `project.json` with the title, artist, audio path, exact duration, the Caveat Bold font path from the visual style reference, and one entry per lyric line.

- Give each line a start and end time from the word timings, the words with their own start and end times, one chalk color, and a doodle name from the allowed list in the visual style reference.

- Assign colors and doodles by lyric meaning. Use at least 4 colors across the video and put a doodle on at least 40 percent of the lines.

## Lint, render, and verify

- Run `python3 ~/workspace/custom-skills/chalk_lyric_video/scripts/lint_chalk.py --project <project>` and fix every error it reports. Never edit the lint script to make a failing project pass.

- Render with `python3 ~/workspace/custom-skills/chalk_lyric_video/scripts/render_chalk.py --project <project>` at 540x960 and 30fps, as a detached process with a log file for any render over a few minutes.

- Verify the finished MP4 with `ffprobe` for resolution, frame rate, exact duration, and audio, then extract frames near the start, middle, and end and read them to confirm the chalk words and doodles are readable.

- Deliver the MP4 with its verified specs, the chosen window in the original song, and any timing uncertainty or source substitution stated plainly.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
