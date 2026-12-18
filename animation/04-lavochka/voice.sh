#!/bin/bash
# Реплики t0..t3.wav (Пётр, Галя, Пётр, Галя; тишина по краям обрезана) -> дорожки и рты.
set -eu
ffmpeg -y -i t0.wav -i t1.wav -i t2.wav -i t3.wav -filter_complex "
[0:a]atempo=1.08,adelay=500[a];[1:a]atempo=1.08,adelay=4850[b];[2:a]atempo=1.08,adelay=9400[c];[3:a]atempo=1.08,adelay=11850[d];
[a]apad=whole_dur=17[ap];[c]apad=whole_dur=17[cp];[b]apad=whole_dur=17[bp];[d]apad=whole_dur=17[dp];
[ap][cp]amix=inputs=2:normalize=0[p];[bp][dp]amix=inputs=2:normalize=0[g]" -map "[p]" -t 17 -ar 48000 petr.wav -map "[g]" -t 17 -ar 48000 galya.wav
python3 mouth.py src/48/mouth.hpp      # открытие рта по громкости, на каждый кадр
python3 sound.py sfx.wav
ffmpeg -y -i petr.wav -i galya.wav -i sfx.wav -filter_complex "[0:a]pan=stereo|c0=0.62*c0|c1=0.38*c0[p];[1:a]pan=stereo|c0=0.38*c0|c1=0.62*c0[g];[p][g]amix=inputs=2:normalize=0,volume=1.6[v];[v]asplit[vk][vm];[2:a]volume=0.6[s];[s][vk]sidechaincompress=threshold=0.03:ratio=4:release=300[sd];[sd][vm]amix=inputs=2:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11[o]" -map "[o]" -ar 48000 mix.wav
ffmpeg -y -i film.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest lavochka.mp4
