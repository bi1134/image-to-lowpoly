# Image to low poly

A Claude Code skill that turns one picture, or only an idea, into a small 3D prop for a game.

AI can make a 3D model from a picture, but the result isn't ready for a game. It has about 100,000 triangles, muddy colours, and dents that nobody drew. A Blender add-on that only calls the AI leaves you with that model. In this skill, the AI model is a middle step. Claude studies it, builds a clean low-poly shape over it in Blender, copies the detail into textures, and gives it new materials that match your picture.

![A chest and a barrel in four steps: concept picture, AI 3D model, rebuilt low-poly shape, finished prop](docs/steps.jpg)

## How it works

1. **Concept.** Bring a picture, or let Claude make one. You approve it before anything else happens.
2. **AI 3D model.** A free online service turns the picture into a detailed model in about 40 seconds.
3. **Clean-up in Blender.** Claude measures the model, builds a new shape with a few hundred triangles, and bakes the detail into normal, roughness and metal maps.
4. **Materials.** Sharp wood, metal and other surfaces come from [Poly Haven](https://polyhaven.com) scans or from your own picture.
5. **Check.** Claude compares the result with your picture from every side and fixes what is wrong.

You get a GLB file, which Unity, Unreal, Godot, Blender and three.js can use, and a web page to spin the model.

## Install

You need [Claude Code](https://code.claude.com/docs), Python 3.10 or newer, and [Blender](https://www.blender.org/download/). I use Blender 5.3. On Windows, also install [Git for Windows](https://git-scm.com/download/win), because the commands use Git Bash.

1. Get the skill:

   ```
   git clone https://github.com/bi1134/image-to-lowpoly "$HOME/.claude/skills/image-to-lowpoly"
   ```

2. Install the Python packages:

   ```
   python -m pip install -r "$HOME/.claude/skills/image-to-lowpoly/requirements.txt"
   ```

3. Add your keys, as described below.
4. Check the setup. This lists what is missing and how to fix it:

   ```
   python "$HOME/.claude/skills/image-to-lowpoly/scripts/check_setup.py"
   ```

If the check can't find Blender, set `BLENDER` to the full path of the program. In PowerShell, with your own path:

```powershell
[Environment]::SetEnvironmentVariable('BLENDER', 'D:\Blender\blender.exe', 'User')
```

Restart Claude Code after you change a setting like this.

## Your keys

Use your own free accounts. Don't paste a key into the chat, and don't put one in a file that you share.

| Service | What it does | Needed? | Free limit |
|---|---|---|---|
| Hugging Face | Makes the detailed 3D model | Yes | 5 minutes of GPU time a day, about 10 models |
| Cloudflare | Makes and edits pictures | No | About 95 pictures a day |

### Hugging Face

1. Make an account at [huggingface.co](https://huggingface.co/join).
2. Open [Access Tokens](https://huggingface.co/settings/tokens) and create a token of the type **Read**.
3. Run `hf auth login` in a terminal and paste the token there.

### Cloudflare

Without Cloudflare you can still bring your own pictures, or make about 3 a day through Hugging Face. Editing a picture and painting a material from your concept do need these keys.

1. Make an account at [cloudflare.com](https://dash.cloudflare.com/sign-up). Stay on the **Workers Free** plan: it stops at the daily limit. The paid plan charges you past it.
2. Open [Workers AI](https://dash.cloudflare.com/?to=/:account/ai/workers-ai) and select **Use REST API**.
3. Select **Create a Workers AI API Token**, then **Create API Token**. Copy the token and the **Account ID**.
4. Save both on your computer. In PowerShell, run these two lines one at a time. Each asks for a value, so the key doesn't stay in your command history.

   ```powershell
   [Environment]::SetEnvironmentVariable('FREE_IMAGE_CF_ACCOUNT', (Read-Host 'Account ID'), 'User')
   ```

   ```powershell
   [Environment]::SetEnvironmentVariable('FREE_IMAGE_CF_TOKEN', (Read-Host 'API token'), 'User')
   ```

   On Mac or Linux, set the same two names in your shell profile.
5. Restart Claude Code.

## Use

Start a new chat in your project folder and say what you want:

- "Make a low-poly treasure chest for my game."
- "Turn this picture into a 3D prop, about 300 triangles." Add the picture.
- "Make this GLB low poly." Add a detailed model that you already have.

## Limits

- It works for props, such as chests, barrels and bottles. Characters need extra work, and fur turns into spikes.
- Results differ between runs. Claude sometimes has to make the AI model twice.
- Up close you can see the flat edges of the shape.
- Your picture goes to a [public app](https://huggingface.co/spaces/Upsampler/trellis-2) made by someone else, and your text goes to the picture service. Don't send private or client work.
- That app can change or go offline. `scripts/to3d.py` is the only file that uses it.
- I tested it on Windows 10. Mac and Linux are not tested.

## Make the 3D model on your own graphics card

This is optional and works on Windows with an NVIDIA card. On my 4 GB card it takes 6 to 9 minutes and uses almost all of the memory.

1. Download `trellis-cuda-windows-x64.zip` from [trellis.cpp](https://github.com/pwilkin/trellis.cpp/releases) and unpack it.
2. Get the q4 model files that its README describes, and put them in `models/q4` inside that folder.
3. Set `TRELLIS_DIR` to the folder, in the same way as `BLENDER` above.

## Credits and license

The code is under the [MIT license](LICENSE). The 3D step runs Microsoft's [TRELLIS.2](https://huggingface.co/microsoft/TRELLIS.2-4B). Scanned materials come from [Poly Haven](https://polyhaven.com) and are CC0. AI made the example pictures. Cloudflare's picture model has [its own terms](https://bfl.ai/legal/terms-of-service), so read them before you sell what you make.

To update, run `git -C "$HOME/.claude/skills/image-to-lowpoly" pull`.
