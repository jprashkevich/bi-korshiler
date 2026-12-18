#!/bin/bash
# Раскладывает голос рассказчика (narr.wav из Higgsfield) по моментам картинки и сводит с музыкой.
# Нужны: film.mp4 (немой рендер), narr.wav, score.wav (python3 sound.py score.wav).
set -eu
ffmpeg -y -i narr.wav -filter_complex "
[0:a]atrim=0.30:3.90,asetpts=N/SR/TB,atempo=1.12,adelay=100|100[a];
[0:a]atrim=4.50:7.18,asetpts=N/SR/TB,atempo=1.12,adelay=3400|3400[b];
[0:a]atrim=7.74:9.62,asetpts=N/SR/TB,atempo=1.12,adelay=5850|5850[c];
[0:a]atrim=10.32:12.18,asetpts=N/SR/TB,atempo=1.12,adelay=7600|7600[d];
[a][b][c][d]amix=inputs=4:normalize=0,aresample=48000,pan=stereo|c0=c0|c1=c0,apad=whole_dur=12[v]" -map "[v]" -t 12 voice12.wav
ffmpeg -y -i score.wav -i voice12.wav -filter_complex "[1:a]asplit[vk][vm];[0:a]volume=0.55[m];[m][vk]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=400[md];[md][vm]amix=inputs=2:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=11[o]" -map "[o]" mix.wav
ffmpeg -y -i film.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest ogonek-naprotiv.mp4
