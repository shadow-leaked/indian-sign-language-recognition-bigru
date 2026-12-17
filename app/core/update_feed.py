"""Read public ISL GitHub releases and download only named, digest-checked assets.

This module NEVER extracts or executes update ZIPs. A separate trusted updater
must verify publisher signatures before applying any downloaded release.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request

REPO = "shadow-leaked/indian-sign-language-recognition-bigru"
RELEASES_URL = f"https://api.github.com/repos/{REPO}/releases?per_page=50"
RELEASES_PAGE = f"https://github.com/{REPO}/releases"
MAX_JSON = 2 * 1024**2
MAX_ASSET = 150 * 1024**2
VERSION_RE = re.compile(r"v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-(alpha|beta|rc)(?:[.-]?(0|[1-9]\d*))?)?\Z")
SHA_RE = re.compile(r"sha256:([a-fA-F0-9]{64})\Z")
ASSET_HOSTS = {"github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com", "github-releases.githubusercontent.com"}

def version_key(tag):
    m = VERSION_RE.fullmatch(str(tag))
    if not m:
        return None
    a,b,c,phase,num = m.groups()
    return int(a),int(b),int(c),{"alpha":0,"beta":1,"rc":2,None:3}[phase],int(num or 0)

def update_asset_name(tag):
    if version_key(tag) is None:
        raise ValueError("Invalid release tag")
    return "ISL_Recognition_" + str(tag).removeprefix("v") + "_Windows_Update.zip"

def safe_url(url, hosts):
    p = urllib.parse.urlparse(url)
    if p.scheme != "https" or p.hostname not in hosts or p.username or p.password or p.port not in (None,443):
        raise ValueError("Unapproved download destination")
    return p

class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self, hosts):
        self.hosts = hosts
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        safe_url(newurl, self.hosts)
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def open_https(url, hosts, accept):
    safe_url(url, hosts)
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ssl.create_default_context()),
        SafeRedirect(hosts))
    req = urllib.request.Request(url,headers={"Accept":accept,"User-Agent":"ISL-Recognition-Update-Centre"})
    response = opener.open(req, timeout=20)
    try:
        safe_url(response.geturl(), hosts)
    except Exception:
        response.close()
        raise
    return response

def select_release(releases, installed, preview=False):
    current = version_key(installed)
    if current is None or not isinstance(releases,list):
        raise ValueError("Unexpected version or release response")
    eligible=[]
    for r in releases:
        if not isinstance(r,dict) or r.get("draft") is not False:
            continue
        tag=r.get("tag_name")
        key=version_key(tag)
        if key is None or key<=current:
            continue
        if not preview and (r.get("prerelease") is not False or key[3]!=3):
            continue
        eligible.append((key,r))
    if not eligible:
        return None
    _,r=max(eligible,key=lambda pair:pair[0])
    tag=r["tag_name"]
    name=update_asset_name(tag)
    result={"tag":tag,"notes":str(r.get("body") or "No release notes supplied.")[:16000],
            "published":str(r.get("published_at") or "")[:10],"asset":None}
    expected_path=f"/{REPO}/releases/download/{tag}/{name}"
    for asset in r.get("assets") or []:
        if not isinstance(asset,dict) or asset.get("name") != name or asset.get("state") != "uploaded":
            continue
        size=asset.get("size")
        digest=SHA_RE.fullmatch(str(asset.get("digest","")))
        url=asset.get("browser_download_url")
        if type(size) is not int or not 1<=size<=MAX_ASSET or not digest or not isinstance(url,str):
            continue
        p=safe_url(url,{"github.com"})
        if urllib.parse.unquote(p.path)!=expected_path or p.query or p.fragment:
            continue
        result["asset"]={"name":name,"url":url,"sha256":digest.group(1).lower(),"size":size}
        break
    return result

def check(installed, preview=False):
    with open_https(RELEASES_URL,{"api.github.com"},"application/vnd.github+json") as response:
        raw=response.read(MAX_JSON+1)
    if len(raw)>MAX_JSON:
        raise ValueError("Release response too large")
    return select_release(json.loads(raw.decode("utf-8")),installed,preview)

def digest_path(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def download(asset, directory, progress=lambda _:None):
    name=asset["name"]
    if not re.fullmatch(r"ISL_Recognition_[0-9A-Za-z.-]+_Windows_Update\.zip",name):
        raise ValueError("Unexpected asset name")
    if not re.fullmatch("[a-f0-9]{64}",asset["sha256"]) or not 1<=asset["size"]<=MAX_ASSET:
        raise ValueError("Invalid asset metadata")
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    destination=directory/name
    if destination.is_file() and not destination.is_symlink():
        if destination.stat().st_size==asset["size"] and digest_path(destination)==asset["sha256"]:
            progress(100)
            return destination
    if destination.is_symlink():
        raise ValueError("Refusing to overwrite a symbolic link")
    import tempfile
    temp=None
    hasher=hashlib.sha256()
    count=0
    try:
        with tempfile.NamedTemporaryFile(prefix="isl-update-",suffix=".part",dir=directory,delete=False) as f:
            temp=Path(f.name)
            with open_https(asset["url"],ASSET_HOSTS,"application/octet-stream") as response:
                while block:=response.read(256*1024):
                    count += len(block)
                    if count>asset["size"]:
                        raise ValueError("Download exceeded expected size")
                    f.write(block)
                    hasher.update(block)
                    progress(min(99,count*100//asset["size"]))
        if count!=asset["size"] or hasher.hexdigest()!=asset["sha256"]:
            raise ValueError("Downloaded ZIP failed SHA-256 or size verification")
        temp.replace(destination)
        progress(100)
        return destination
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)

def error_message(exc):
    if isinstance(exc,urllib.error.HTTPError):
        if exc.code in (403,429):
            return "GitHub rate limit or access restriction. Try later."
        return f"GitHub returned HTTP {exc.code}. Check again later."
    if isinstance(exc,(urllib.error.URLError,TimeoutError)):
        return "GitHub could not be reached. Check the connection and try again."
    return str(exc)[:300] or "Update operation failed."
