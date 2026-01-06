#!/bin/python3
# Last tested in: 2026 January
# Confidence in continued functioning: Strong
from os import makedirs
from os.path import dirname, basename, join
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import shutil
import traceback

listing_link = "http://sentimentalcorp.org/SDR/index.html"

def get_links(u: str) -> [str]:
	r = []
	resp = requests.get(u)
	resp.raise_for_status()
	soup = BeautifulSoup(resp.text, "html.parser")
	for a in soup.find_all("a"):
		h = a.get("href")
		if not h: raise Exception("Missing href")
		h = urljoin(u, h)
		r.append(h)
	return r

def download_album(l) -> None:
	def url2basename(url : str) -> str:
		name = urlparse(url).path
		name = dirname(name).strip("/")
		name = basename(name)
		return name
	def download_file(url : str, dest_path : str) -> None:
		resp = requests.get(url, stream=True)
		resp.raise_for_status()
		resp.raw.decode_content = True
		with open(dest_path, "wb") as f:
			shutil.copyfileobj(resp.raw, f)

	canonical_name = url2basename(l)
	makedirs(canonical_name, exist_ok=True)

	resp = requests.get(l)
	resp.raise_for_status()
	soup = BeautifulSoup(resp.text, "html.parser")

	# Cover image (the only img tag's src)
	img = soup.find("img")
	if img and img.get("src"):
		cover_link = urljoin(l, img.get("src"))
		dest       = join(canonical_name, "cover.jpg")
		download_file(cover_link, dest)
	else:
		print(f"\033[33mFailed to find cover for '{l}'.\033[0m")

	# Lyrics (all visible text from <p> tags)
	# NOTE: trying to extract the text contents here will yield poor results
	lyrics = [str(p) for p in soup.find_all("p")]
	lyrics = "\n\n".join(lyrics)
	dest   = join(canonical_name, "lyrics.txt")
	if lyrics:
		with open(dest, "w", encoding="utf-8") as f:
			f.write(lyrics)
	else:
		print(f"\033[33mFailed to find lyrics for '{l}'.\033[0m")

	# Songs (divs of class 'amazingaudioplayer-source' with data-src attributes)
	song_links = []
	for div in soup.find_all("div", class_="amazingaudioplayer-source"):
		ds = div.get("data-src")
		ds = urljoin(l, ds)
		song_links.append(ds)

	for s in song_links:
		dest = basename(urlparse(s).path)
		dest = join(canonical_name, dest)
		download_file(s, dest)

links = get_links(listing_link)
print(f"Downloading: {links}.")
for l in links:
	try:
		print(f"Downloading '{l}'... ", end='', flush=True)
		download_album(l)
		print(f"Done.", flush=True)
	except Exception as e:
		print(f"\033[31mERROR: Failed to download '{l}'! {e}\033[0m")
		traceback.print_exc()
