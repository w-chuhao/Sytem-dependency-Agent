"""Verify that the installed Torch build can perform CPU calculations."""


def main():
    try:
        # Torchvision uses Pillow; initialize it before Torch's Windows DLLs.
        from PIL import Image
        import torch
        import torchvision
        print("Torch:", torch.__version__, "| torchvision:", torchvision.__version__)
        print("CUDA build:", torch.version.cuda, "| ROCm build:", torch.version.hip)
        kind = "GPU-enabled build, testing on CPU" if torch.version.cuda or torch.version.hip else "CPU-only build"
        print(kind)
        tensor = torch.tensor([[1.0, 2.0], [3.0, 4.0]], device="cpu")
        result = tensor @ tensor
        assert torch.equal(result, torch.tensor([[7.0, 10.0], [15.0, 22.0]], device="cpu"))
        print("PASS: Torch import, torchvision import and CPU matrix calculation.")
        return 0
    except Exception as error:
        print("FAIL: Torch check:", type(error).__name__, str(error))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
