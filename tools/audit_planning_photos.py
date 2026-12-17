"""Audit the actual public planning image references; never access private state."""
from __future__ import annotations

import argparse
from io import BytesIO
import json
from pathlib import Path
import time
from urllib.request import Request, urlopen

from PIL import Image
from attractions_model import load_attractions
from itinerary_flow_model import destinations
from ux55_visual_outing_ui import destination_preview
from destination_photo_assets import preferred_destination_photo
from ux501_destination_photo_service import curated_destination_photo
from commons_client import USER_AGENT, is_image_url, file_path_title, fetch_photo

MAX_BYTES = 16 * 1024 * 1024


def validate_image(photo):
    if photo.get("local_path"):
        with Image.open(photo["local_path"]) as image:
            image.load()
            return {"kind":"local","width":image.width,"height":image.height}
    url=photo["url"]
    title=file_path_title(url)
    if title:
        resolved=fetch_photo(title)
        if not resolved:
            raise ValueError("Commons imageinfo unavailable or license rejected")
        url=resolved["url"]
    if not is_image_url(url):
        raise ValueError("Image host not permitted")
    with urlopen(Request(url,headers={"User-Agent":USER_AGENT,"Accept":"image/*"}),timeout=15) as response:
        if not is_image_url(response.geturl()):
            raise ValueError("Unexpected image redirect")
        raw=response.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError("Image exceeds audit download limit")
    with Image.open(BytesIO(raw)) as image:
        image.load()
        return {"kind":"remote","width":image.width,"height":image.height,"url":url}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    catalog=load_attractions()
    rows=[]
    for dest in destinations(catalog):
        view=destination_preview(dest,catalog)
        photo=preferred_destination_photo({**dest,"photo":view["photo"]},
                                           curated_destination_photo(dest["id"]))
        row={"id":dest["id"],"stage":dest["stage"],"name":dest["name"],
             "source":(photo or {}).get("source_page")}
        try:
            if not photo:
                raise ValueError("No registered reference")
            row.update(validate_image(photo),status="decoded")
        except (OSError,ValueError,KeyError,TypeError) as exc:
            row.update(status="unverified",reason=str(exc))
        rows.append(row)
        print(json.dumps(row,ensure_ascii=False),flush=True)
        args.output.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf-8")
        if not (photo or {}).get("local_path"):
            time.sleep(0.4)
    print("Decoded",sum(r["status"]=="decoded" for r in rows),"/",len(rows),flush=True)
    return int(any(r["status"]!="decoded" for r in rows))


if __name__=="__main__":
    raise SystemExit(main())
