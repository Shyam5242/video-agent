# How a video agent works

## From words to a plan
A video agent starts with a topic or an article. It breaks the material into short scenes. Each scene gets a heading, a few on-screen points and a line of narration.

## Giving it a voice
A text-to-speech engine reads the narration aloud. Piper runs on your own computer, so no account is needed. The length of each recording decides how long its scene stays on screen.

## Drawing the pictures
Every scene is drawn as a still image with large, readable text. Simple layouts cover lists, steps, figures and quotes. A progress bar shows the viewer how far along they are.

## Putting it together
The ffmpeg tool turns each image into a short clip. It joins the clips, adds the narration and saves an MP4 file. Subtitles are included, so the video also works with the sound off.

## You stay in charge
The whole plan lives in one readable file. Change a sentence, render again, and only the scenes you edited are rebuilt.
