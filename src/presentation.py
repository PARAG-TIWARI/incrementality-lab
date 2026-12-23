"""Create a four-page report and a captioned screen walkthrough. Requires FFmpeg."""

import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter


def main():
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        folder = Path(tmp)
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = browser.new_page(viewport={"width": 1380, "height": 1030})
        page.goto(Path("index.html").resolve().as_uri())
        page.evaluate("document.fonts.ready")
        writer = PdfWriter()
        for name in ["strategy", "economics", "design", "audit"]:
            page.click("#" + name + "Btn")
            output = folder / f"{name}.pdf"
            page.pdf(path=str(output), prefer_css_page_size=True, print_background=True)
            pdf = PdfReader(output)
            if len(pdf.pages) != 1:
                raise ValueError("Print overflow: " + name)
            writer.append(pdf)
        writer.add_metadata({"/Title": "Incrementality Lab", "/Author": "Parag Tiwari"})
        writer.write("docs/Incrementality-Lab.pdf")
        frames = []

        def snap(title, seconds=4):
            page.evaluate(
                """title=>{
              let sub=document.getElementById('sub');
              if(!sub){sub=document.createElement('div');sub.id='sub';
              sub.style='position:fixed;left:0;right:0;bottom:0;background:#121f3a;color:white;text-align:center;padding:20px;font:500 23px DM';
              document.body.append(sub)}
              sub.textContent=title;
            }""",
                title,
            )
            name = f"frame{len(frames)}.png"
            page.screenshot(path=str(folder / name))
            frames.append((name, seconds))

        page.click("#strategyBtn")
        snap(
            "01   /   With only 20% reach, which targeting rule generates more conversions?"
        )
        for i in range(25, 101, 5):
            page.fill("#reach", str(i))
            snap(
                "02   /   As reach approaches 100%, all three policies select the same audience.",
                0.13 if i < 100 else 3,
            )
        page.click("#reset")
        page.select_option("#metric", "visits")
        snap(
            "03   /   Switch to visits. The interval crosses zero, so the lead is unclear."
        )
        page.click("#reset")
        page.click("#economicsBtn")
        snap(
            "04   /   Test the economics with a $40 contribution margin and $100 per 1,000 selected."
        )
        page.click('[data-depth="40"][data-cost="150"]')
        snap(
            "05   /   At 40% reach and a higher cost, estimated contribution turns negative."
        )
        page.click("#reset")
        page.click("#designBtn")
        snap(
            "06   /   Set the minimum gain a fresh experiment should be able to detect."
        )
        page.fill("#gain", "40")
        snap(
            "07   /   A larger minimum effect reduces the number of eligible users required."
        )
        page.click("#auditBtn")
        snap(
            "08   /   Check the holdout counts, feature balance and limits of the source data."
        )
        browser.close()
        (folder / "list").write_text(
            "".join(f"file {n}\nduration {d}\n" for n, d in frames)
            + "file "
            + frames[-1][0]
            + "\n"
        )
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "concat",
                "-i",
                str(folder / "list"),
                "-vf",
                "fps=25,format=yuv420p",
                "-c:v",
                "libx264",
                "-threads",
                "4",
                "-crf",
                "18",
                "-movflags",
                "+faststart",
                "docs/Walkthrough.mp4",
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
