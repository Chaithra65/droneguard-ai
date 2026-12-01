"""Usage: python -m scripts.generate_sample_video intrusion data/sample_intrusion.mp4"""
import sys
from app.synthetic import generate_video

scenario = sys.argv[1] if len(sys.argv) > 1 else "intrusion"
out = sys.argv[2] if len(sys.argv) > 2 else f"data/sample_{scenario}.mp4"
print(generate_video(out, scenario))
