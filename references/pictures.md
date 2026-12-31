# Make or edit a picture

```bash
python "$S/scripts/picture.py" "prompt" out.png [ratio] [seed] [--ref=picture.png ...]
```

Ratios: 1:1 (default), 9:7, 7:9, 4:3, 3:4, 3:2, 2:3, 16:9, 9:16, 21:9, 9:21. Output is a PNG or JPEG, about 1 megapixel; the script prints the real file name and which service made it.

It uses Cloudflare when `FREE_IMAGE_CF_ACCOUNT` and `FREE_IMAGE_CF_TOKEN` are set, otherwise Hugging Face. Never print, log or ask for the token in chat; the user sets it themselves.

1. Write a full prompt: subject, setting, light, framing, style. Put any text to show in the image in quotes.
2. Put the style first and name the medium. The model drifts to photos: "painted" alone gave a photo-like result. Try "Flat 2D gouache illustration, visible brush strokes, ...".
3. Run it. Save into the project folder with a new name; the script will not overwrite a file.
4. Look at the image with Read before showing it. Check hands, text and style. If it is wrong, fix the prompt and retry once; each try uses the daily limit.
5. Show it to the user and give the seed. On Cloudflare the same seed keeps the composition but changes details, so keep every image you like; you cannot recreate it.

## Edit a picture or keep a character the same

Pass up to 4 pictures with `--ref=`. This needs the Cloudflare keys and Pillow. Call them "image 1", "image 2" in the prompt. The script shrinks them below 512 pixels, so add a second, close crop of the face to keep it recognisable.

- To edit: "Edit image 1. Keep the same face, pose, camera and style. Change only this: ...".
- For turnaround views: make the front view first, then use it as image 1 for the side and back. Say exactly where the nose or back points. Ask for "exactly one tail"; the back view tends to copy the front's tail as well.
- Each edit drifts a little, so go back to the approved picture as a reference, not to the last edit.

## Limits

- Cloudflare: about 95 images a day by its price list (10,000 free neurons, 104 per image), reset at 00:00 UTC. On the Workers Free plan it stops at the limit; on a paid plan it charges.
- Hugging Face: expect only about 3 images a day. It gives 2 minutes of GPU time a day without an account, and in testing the 4th image was refused. The refusal is `event: error, data: null`; it resets 24 hours after the first use. Plan the prompt well, make one image at a time, and when refused say so and stop. Do not try to get around the limit.
- The prompt goes to a public third-party server. Leave out private names, client details and secrets.
- No transparent background. For sprites, ask for a plain solid background and remove it afterwards.
- Both models are Apache 2.0 on Hugging Face. Cloudflare's page for FLUX.2 klein links Black Forest Labs' own terms; check them before commercial use. Do not copy real brands, living artists' styles or real people.
