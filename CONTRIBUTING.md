# Add your move

About 10 minutes if your animation is ready. You need a free GitHub account and Roblox Studio. You do not need to code or install anything.

## 1. Make it

- Use an **R6** character, and the Animation Editor or Moon Animator 2.
- Start and end in the normal standing pose.
- It must be **your own work**. No moves copied from a game, a paid pack or Mixamo.
- Need an idea? See [moves people want](WANTED.md).

## 2. Turn it into text

1. Save the animation. In Moon Animator 2, press **Export Rigs**.
2. In the Explorer, click your animation once so it is selected: `ServerStorage` > `RBX_ANIMSAVES` > your rig > your animation.
3. Open [this script](studio/ExportMove.luau) and press the copy button.
4. Paste it in a text editor and change the four lines at the top: `NAME`, `GITHUB_NAME`, `ABOUT` and `TAGS`. Then paste all of it into the **Command Bar** in Studio and press Enter.
5. A script called `MOVE_FILE` opens. Copy everything in it.

Want the game to know when the hit lands? Add an **Animation Event** called `Hit` in the Animation Editor before step 1. It comes along by itself.

The script has not been tried in Studio yet. If it does not work, [tell us](../../issues) and paste the red text from the Output window.

## 3. Send it

1. Click **[new move file](../../new/main/moves?filename=my_move.json)**. If GitHub asks, press **Fork this repository**.
2. Change `my_move` to your move's name, in small letters with `_` between words: `spin_kick.json`.
3. Paste your text in the big box.
4. Press **Commit changes**, then **Propose changes**, then **Create pull request**.

## 4. What happens next

- A robot checks the file in a few minutes. For your first move, a person has to start it.
- If there is a red cross, click it. It says what to fix and at which second. Edit the same file and it checks again.
- A person looks at it and answers **within a day**.
- When it is accepted, your preview, download and name show up on the front page by themselves.

## What makes a move good

| Do | Not |
|---|---|
| A small move the other way first, then the action | Starting at full speed |
| The fast part in 0.05 to 0.15 seconds | The same speed all the way |
| Go a little too far, then settle | Stopping dead |
| Turn the whole body, let arms and head follow a bit later | Only moving one arm |
| Lift a foot to move it | Sliding feet |

![Good timing: wind-up, hit, settle](previews/heavy_slam.png)

## No Studio? Write it by hand

Copy the [template](template/my_move.json), change the numbers and send it the same way. [What the numbers mean](docs/format.md).

The legs hang on the torso. When the torso turns or leans, the feet go with it, so turn the legs back the same amount to keep the feet still. The check tells you when a foot slides.

## Check it on your own computer (not needed)

```
pip install numpy pillow bpy
python tools/check.py moves/my_move.json
python tools/preview.py moves/my_move.json
```

The preview also needs the free program `ffmpeg`.

Want to help with something else, like R15 or the player script? Open an [issue](../../issues) first, so nobody does the same work twice.
