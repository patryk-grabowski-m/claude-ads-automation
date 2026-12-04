# Music

Put tracks (MP3 or WAV) here and add each one to `licenses.csv`. The agent only uses tracks with `ads_ok = yes`.

Before you mark a track `yes`, check its license:
1. Commercial use in ads and social media is allowed (not only "free for profit" on YouTube).
2. Whether the author must be credited in the post. If so, set `needs_credit = yes` and the agent adds the credit.
3. Whether the track is registered in Content ID or Meta Rights Manager. If so, Meta can mute the video or reject the ad.

Good free sources: Pixabay Music (pixabay.com/music, commercial use, no credit needed; skip tracks marked Content ID).
Run `python <plugin>/tools/beats.py music/<track>.mp3` to get BPM and the drop for cutting on the beat.
Without a track the renderer uses a quiet generated pad (fine for drafts).
