#
# Copyright 2024-2026 AllStarLink Inc., Jason McCormick N8EI
#
# Distributed under the MIT License
# https://opensource.org/license/mit
#
"""Prepare a piper voice: report phoneme timing, and speak repeatably.

A piper (VITS) model computes how many audio frames each phoneme lasts,
rounding them with a single Ceil operation, but does not normally output
them. Marking that tensor as an extra graph output lets piper report where
each phoneme falls in the audio, which the engine uses to cut a short word
out of a carrier sentence. The voice's sound is unchanged.

The model also draws new random noise every time it speaks, so the same
words come out a little differently each time and now and then badly.
Replacing the random operations with a fixed table of the same kind of
noise makes a voice say the same text the same way every time.

Needs the onnx Python package (Debian: python3-onnx). Run as:

    python3 -m asl3tts.alignment MODEL.onnx [OUTPUT.onnx]
"""

import sys


# Changing any of these changes how every prompt sounds; bump SYNTH_VERSION
# in engine.py too.
NOISE_SEED = 2
NOISE_CHANNELS = 192
NOISE_FRAMES = 2048             # about 24 s of speech, then it repeats
NOISE_NAME = "asl3tts_noise"


class AlignmentError(Exception):
    pass


def has_alignment_output(model_path):
    """True if the model file already has more than one output."""
    import onnx
    return len(onnx.load(model_path, load_external_data=False).graph.output) > 1


def _add_timing(model, model_path):
    import onnx
    ceil_outputs = [out for node in model.graph.node if node.op_type == "Ceil"
                    for out in node.output]
    if len(ceil_outputs) != 1:
        raise AlignmentError(f"{model_path}: expected one Ceil operation, found "
                             f"{len(ceil_outputs)}; not a standard piper voice")
    info = onnx.helper.ValueInfoProto()
    info.name = ceil_outputs[0]
    model.graph.output.append(info)


def _fix_noise(model, seed=NOISE_SEED):
    """Replace each RandomNormalLike with a lookup in a fixed noise table."""
    import numpy as np
    from onnx import helper, numpy_helper
    nodes = [n for n in model.graph.node if n.op_type == "RandomNormalLike"]
    if not nodes:
        return False
    # RandomState's output is guaranteed not to change between numpy versions
    table = np.random.RandomState(seed).standard_normal(
        (1, NOISE_CHANNELS, NOISE_FRAMES)).astype(np.float32)

    def const(name, value):
        model.graph.initializer.append(
            numpy_helper.from_array(np.array(value, dtype=np.int64), f"{NOISE_NAME}_{name}"))
        return f"{NOISE_NAME}_{name}"

    model.graph.initializer.append(numpy_helper.from_array(table, NOISE_NAME))
    zero, one, two = const("zero", 0), const("one", 1), const("two", 2)
    frames = const("frames", NOISE_FRAMES)
    for num, node in enumerate(nodes):
        def out(name):
            return f"{NOISE_NAME}_{num}_{name}"
        # Start each use in a different place so their noise is unrelated
        start = const(f"{num}_start", num * NOISE_FRAMES // len(nodes))
        new = [
            helper.make_node("Shape", [node.input[0]], [out("shape")]),
            helper.make_node("Gather", [out("shape"), one], [out("channels")]),
            helper.make_node("Gather", [out("shape"), two], [out("length")]),
            helper.make_node("Range", [zero, out("channels"), one], [out("rows")]),
            helper.make_node("Add", [start, out("length")], [out("end")]),
            helper.make_node("Range", [start, out("end"), one], [out("steps")]),
            helper.make_node("Mod", [out("steps"), frames], [out("cols")]),
            helper.make_node("Gather", [NOISE_NAME, out("rows")], [out("part")], axis=1),
            helper.make_node("Gather", [out("part"), out("cols")], [node.output[0]], axis=2),
        ]
        # Nodes must stay in order, so put the new ones where the old one was
        at = list(model.graph.node).index(node)
        model.graph.node.remove(node)
        for k, n in enumerate(new):
            model.graph.node.insert(at + k, n)
    return True


def prepare_voice(model_path, output_path=None, seed=NOISE_SEED):
    """Write model_path to output_path (default: in place), prepared.

    Returns False if the model was already prepared, True if it was changed.
    """
    import onnx
    model = onnx.load(model_path)
    changed = False
    if len(model.graph.output) < 2:
        _add_timing(model, model_path)
        changed = True
    if _fix_noise(model, seed):
        changed = True
    if changed or (output_path and output_path != model_path):
        onnx.save(model, output_path or model_path)
    return changed


def main(argv):
    if len(argv) not in (2, 3):
        print("usage: python3 -m asl3tts.alignment MODEL.onnx [OUTPUT.onnx]", file=sys.stderr)
        return 2
    try:
        changed = prepare_voice(argv[1], argv[2] if len(argv) == 3 else None)
    except AlignmentError as e:
        print(e, file=sys.stderr)
        return 1
    print(f"{argv[1]}: {'prepared' if changed else 'already prepared'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
