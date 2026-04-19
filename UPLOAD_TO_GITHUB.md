# Upload to GitHub

This folder is prepared as a GitHub-ready repository snapshot.

## Option 1: Upload with the GitHub Web UI

1. Create a new empty repository on GitHub.
2. Open the new repository page.
3. Choose `uploading an existing file` or drag this folder's contents into the web page.
4. Commit the upload.

Recommended repository name:

`metacognitive-memory`

## Option 2: Upload with Git

From inside this folder:

```bash
git init
git add .
git commit -m "Initial public release"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

## Recommended First Release

- repository name: `metacognitive-memory`
- first tag: `v0.1.0`
- release notes source: `RELEASE_NOTES_v0.1.0.md`

## Before You Publish

- update `CITATION.cff` with the final public author metadata
- update the README citation section once the paper link is public
- if you want, create a GitHub Release and paste in `RELEASE_NOTES_v0.1.0.md`
