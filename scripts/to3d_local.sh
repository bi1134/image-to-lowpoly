# bash to3d_local.sh cutout.png out.glb   -> detailed model on the graphics card of this PC (TRELLIS.2, 6 to 9 minutes, needs 3.9 of 4 GB). Only for when the free online limit is used up.
# Close other programs that use the card. The picture needs a transparent background: see cutout.py.
: "${TRELLIS_DIR:?Set TRELLIS_DIR to the folder that holds trellis-cli.exe and models/q4}"
T=$(cygpath -u "$TRELLIS_DIR"); in=$(cygpath -w "$(realpath "$1")"); out=$(cygpath -w "$(realpath -m "$2")"); log="${2%.glb}.log"; shift 2
nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -lms 500 > "$log.mem" & m=$!
s=$(date +%s); "$T/trellis-cli.exe" "$in" "$out" --models "$(cygpath -w "$T/models/q4")" --require-gpu --webp off -v --res 512 --atlas 2048 --seed 11 "$@" > "$log" 2>&1; r=$?
kill $m; echo "exit $r, $(($(date +%s)-s)) s, highest graphics memory $(sort -n "$log.mem" | tail -1) MiB"; rm -f "$log.mem" "${log%.log}.ply"; exit $r
