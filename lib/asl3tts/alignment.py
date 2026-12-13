#
# Copyright 2024-2026 AllStarLink Inc., Jason McCormick N8EI
#
# Distributed under the MIT License
# https://opensource.org/license/mit
#
"""Let a piper voice report phoneme timing (alignments).

A piper (VITS) model computes how many audio frames each phoneme lasts,
rounding them with a single Ceil operation, but does not normally output
them. Marking that tensor as an extra graph output lets piper report where
each phoneme falls in the audio, which the engine uses to cut a short word
out of a carrier sentence. The voice's sound is unchanged.

Needs the onnx Python package (Debian: python3-onnx). Run as:

    python3 -m asl3tts.alignment MODEL.onnx [OUTPUT.onnx]
"""

import sys


class AlignmentError(Exception):
    pass


def has_alignment_output(model_path):
    """True if the model file already has more than one output."""
    import onnx
    return len(onnx.load(model_path, load_external_data=False).graph.output) > 1


def add_alignment_output(model_path, output_path=None):
    """Write model_path to output_path (default: in place) with timing output.

    Returns False if the model already has it, True if it was added.
    """
    import onnx
    model = onnx.load(model_path)
    if len(model.graph.output) > 1:
        if output_path and output_path != model_path:
            onnx.save(model, output_path)
        return False
    ceil_outputs = [out for node in model.graph.node if node.op_type == "Ceil"
                    for out in node.output]
    if len(ceil_outputs) != 1:
        raise AlignmentError(f"{model_path}: expected one Ceil operation, found "
                             f"{len(ceil_outputs)}; not a standard piper voice")
    info = onnx.helper.ValueInfoProto()
    info.name = ceil_outputs[0]
    model.graph.output.append(info)
    onnx.save(model, output_path or model_path)
    return True


def main(argv):
    if len(argv) not in (2, 3):
        print("usage: python3 -m asl3tts.alignment MODEL.onnx [OUTPUT.onnx]", file=sys.stderr)
        return 2
    try:
        added = add_alignment_output(argv[1], argv[2] if len(argv) == 3 else None)
    except AlignmentError as e:
        print(e, file=sys.stderr)
        return 1
    print(f"{argv[1]}: {'added' if added else 'already has'} alignment output")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
