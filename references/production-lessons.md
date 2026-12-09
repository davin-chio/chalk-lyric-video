# Production Lessons

Read this file before every new song. These lessons come from real productions on this machine.

- Render at 540x960 and 30fps by default. This machine has no GPU, and higher resolutions multiply render time without a matching quality gain for this flat chalk style.
- Run long renders as a detached process that writes a log file. An attached render was killed mid run during an earlier lyric video production, and the detached rerun finished cleanly.
- Use the faster-whisper small model by default. The medium model download timed out on this machine during an earlier production, and small plus the official lyrics prompt aligned well.
- Feed audio to faster-whisper as a numpy array from a 16 kHz mono WAV. The file path route crashed through PyAV on this machine.
- Never trust a single Whisper pass on a noisy tail. If the tail repeats or invents words, transcribe line by line with each official line as the prompt and anchor each line start to the synced LRCLIB timestamps.
- Verify the LRCLIB track before use. A first search hit can be the wrong language version or a different recording with different spelling, and the lint gate will fail the project on any word mismatch.
- Official music videos can be blocked by a YouTube bot check for every player client. A lyric upload that carries the same studio recording is an acceptable audio source when its duration and lyric timeline match the LRCLIB record, and the substitution must be reported to the user.
- Check 3 extracted frames from the final MP4 before delivering, at the start, middle, and a late board. A clean render log does not prove the words are readable.
