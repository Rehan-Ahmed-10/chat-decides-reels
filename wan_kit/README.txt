WAN KIT for @chat.decidestv
===========================
1. Make an Alibaba Cloud account: https://www.alibabacloud.com  (international site)
2. Open Model Studio, switch the region to Singapore, activate it, and create an API key.
3. Add a small balance (about $10 covers all 5 horror stories: 20 clips x 5 s at 720P).
4. In this folder, rename .env.example to .env and paste the key after DASHSCOPE_API_KEY=
5. Open a terminal in this folder and run:   py generate.py
   It shows the estimated cost and asks you to type yes.
   Clips land in clips\<story>\1.mp4 ... 4.mp4 (takes roughly 5-15 minutes).
6. Tell Claude "clips are ready". Claude reads the clips folder, adds the narration,
   scary text and sound, and posts the reels.

For the 3D cartoon comedy reels:  py generate.py comedy.json   (20 clips, about $10)
To make only one story:  py generate.py h3_the_desert_road
Never send the .env file or the key to anyone, including Claude.
