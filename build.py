"""Builds Parcel_Monitoring_Overview.pdf (14 A4 pages, Pillow only). Run: uv run python docs/share/build.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pages_a, pages_b

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Parcel_Monitoring_Overview.pdf")
imgs = []
for n in [1, 2, 3, 4, 5, 6, 7, "7b", 8, 9, 10, 11, 12, 13]:
    fn = getattr(pages_a, f"p{n}", None) or getattr(pages_b, f"p{n}")
    imgs.append(fn().im)
imgs[0].save(out, "PDF", resolution=300.0, save_all=True, append_images=imgs[1:], quality=92,
             title="Warehouse parcel monitoring: project overview", author="Project team")
print(out, os.path.getsize(out) // 1024, "KB")
