
import asyncio
import shutil
import uuid

from pathlib import Path
from urllib.parse import urlparse


BASE_DIR = Path(__file__).resolve().parents[2]
REPOSITORY_DIR = BASE_DIR / "storage" / "repositories"


def validate_github_url(url: str):
    parsed = urlparse(url)

    if (
        parsed.scheme != "https"
        or parsed.hostname != "github.com"
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Only valid HTTPS GitHub repository URLs are allowed")

    parts = parsed.path.strip("/").split("/")

    if len(parts) != 2 or not all(parts):
        raise ValueError("Invalid GitHub repository URL")

    return f"https://github.com/{parts[0]}/{parts[1]}.git"


async def clone_repository(repo_id: int, github_url: str):
    clone_url = validate_github_url(github_url)

    REPOSITORY_DIR.mkdir(parents=True, exist_ok=True)

    target_dir = REPOSITORY_DIR / str(repo_id)
    temp_dir = REPOSITORY_DIR / f".tmp-{repo_id}-{uuid.uuid4().hex}"

    if target_dir.exists():
        raise FileExistsError("Repository has already been cloned")

    process = None

    try:
        process = await asyncio.create_subprocess_exec(
            "git",
            "clone",
            "--depth",
            "1",
            "--",
            clone_url,
            str(temp_dir),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        stdout, stderr = await asyncio.wait_for(
            process.communicate(),
            timeout=180
        )

        if process.returncode != 0:
            raise RuntimeError(stderr.decode(errors="replace"))

        temp_dir.rename(target_dir)

        return target_dir

    except asyncio.TimeoutError:
        if process and process.returncode is None:
            process.kill()
            await process.wait()

        raise RuntimeError("Repository cloning timed out")

    finally:
        if temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)
