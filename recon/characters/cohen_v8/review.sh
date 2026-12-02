#!/bin/bash
# review clip: row1 his clip | v7 test 23 front | v8 test 24 front ; row2 label | v7 3/4 | v8 3/4 ; normal speed with his audio, then a slowed copy without audio
D=/mnt/project-files/cohen-avatar/v7-head; O=/mnt/project-files/cohen-avatar/v8-review; mkdir -p $O
A=$D/cohen_head_video_test_23.mp4; B=$D/cohen_head_video_test_24.mp4
F="[0:v]crop=1080:400:0:40,split=3[a0][a1][a2];[1:v]crop=1080:400:0:40,split=2[b0][b1];
[a0]crop=360:400:0:0[his];[a1]crop=360:400:360:0[v7f];[a2]crop=360:400:720:0[v7q];[b0]crop=360:400:360:0[v8f];[b1]crop=360:400:720:0[v8q];
color=c=white:s=360x400:d=60[blank];
[his]drawtext=text='his clip':x=10:y=10:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.5[h];
[v7f]drawtext=text='before (v7 test 23)':x=10:y=10:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.5[p];
[v8f]drawtext=text='after (v8 test 24)':x=10:y=10:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.5[q];
[h][p][q]hstack=3[r1];[blank][v7q][v8q]hstack=3,setpts=PTS-STARTPTS[r2];[r1][r2]vstack=shortest=1[v]"
ffmpeg -loglevel error -y -i $A -i $B -filter_complex "$F" -map "[v]" -map 1:a? -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -shortest $O/cohen_v8_review_speaking.mp4
ffmpeg -loglevel error -y -i $O/cohen_v8_review_speaking.mp4 -filter:v "setpts=2.0*PTS" -an -c:v libx264 -crf 20 -pix_fmt yuv420p $O/cohen_v8_review_speaking_slow50.mp4
ls -la $O
