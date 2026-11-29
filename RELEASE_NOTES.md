## Vice 2.19.0, Roblox and Sober edition

A fork of [Vice](https://github.com/splitshotz/Vice) built for Roblox on Sober. It works with any game.

### Install

```
git clone -b overlay-mouse-style https://github.com/1to10fr/Viceidk ~/ViceMine
cd ~/ViceMine && ./install.sh
```

Already installed? Run `cd ~/ViceMine && git pull && ./install.sh`, then `systemctl --user restart vice`.

### New

- **Keyboard and mouse overlay.** Outlined, leaning keys with a drawn mouse. Pick the compact, full-keyboard or a custom set of keys in Settings. Choose which keys show, the size and how see-through it is.
- **Overlay inside the clip.** Game-window clips get the overlay burned into the video, in the same style as on screen. It runs after you stop playing so it never costs frames. Your untouched recording is kept in `.keys/original`.
- **Game-only audio.** Clips hold just the game's own sound, so calls and music stay out. One switch in Settings, Audio.
- **Share links that work.** The public Cloudflare link now waits until the tunnel is connected. Every clip has a Copy link button, and the link opens a page that plays the video and embeds in Discord. A desktop notice shows the link when a clip saves.
- **Sober and Roblox.** Detects Sober, shows the Roblox game name in your Discord status and tags clips with it.
- **Sharper clips.** Records at a fixed high quality instead of the encoder's soft default.

### Notes

- Overlay copies are made only when no game is running. Clips show the overlay a few seconds after you close the game.
- Install `xclip` (`sudo apt install xclip`) to let Vice copy links to your clipboard.
- Clips that recorded your whole screen already contain the live overlay, so nothing is added to them.
