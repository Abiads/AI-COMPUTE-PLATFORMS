# Day 11 Notes — Git & GitHub (Syllabus Sessions 11 & 12)

## 1. Inside `.git/` (`tree -L 2 .git`)
When you initialize a Git repository (`git init`), Git creates a hidden `.git/` directory containing the entire version history:

| Path inside `.git/` | Role |
| :--- | :--- |
| `HEAD` | Points to the active branch (e.g. `ref: refs/heads/master`) or a detached commit SHA. |
| `config` | Local repo settings: remotes (`origin`, `upstream`, `abiads`), branch tracking, and user info. |
| `index` | Binary **Staging Area** holding the snapshot prepared for the next `git commit`. |
| `objects/` | Content-addressable database storing **blobs** (file contents), **trees** (directories), **commits**, and **tags** by SHA-1 hash. |
| `refs/heads/` | Pointers to local branch tips (e.g. `refs/heads/master`). |
| `refs/remotes/` | Pointers to last-fetched remote branch tips (`origin/master`, `upstream/master`, `abiads/master`). |
| `hooks/` | Automation scripts triggered on events like `pre-commit` or `pre-push`. |
| `logs/` | Reflog history (`HEAD` and branch movements) used to recover lost commits. |

---

## 2. The Four Git Areas
1. **Working Directory:** Your editable files on disk.
2. **Staging Area (`.git/index`):** Changes queued via `git add`.
3. **Local Repository (`.git/objects`):** Permanent snapshots created via `git commit`.
4. **Remote Repositories (`GitHub`):** Shared servers (`upstream`, `origin`, `abiads`) synced via `fetch`, `pull`, and `push`.

---

## 3. Essential Git & GitHub Commands

### Setup & Identity
```bash
git init
git config --global user.name "abs6187"
git config --global user.email "23f2000876@ds.study.iitm.ac.in"
git remote -v
```

### Daily Workflow
```bash
git status -s
git diff
git add -A
git commit -m "Clear commit message"
git log --oneline --graph --decorate -n 10
```

### Fork & Upstream Sync + Multi-Remote Push
```bash
# Pull latest instructor updates from upstream
git pull upstream master --no-edit

# Resolve merge conflict keeping your local file
git checkout --ours <file>
git add <file>
git commit --no-edit

# Push to both origin (Abs6187) and abiads (Abiads)
.\push_all.ps1
```

### Branching & Merging
```bash
git checkout -b feature-branch      # Create & switch to new branch
git switch master                   # Switch back to master
git merge feature-branch            # Merge feature-branch into master
git branch -d feature-branch        # Delete merged branch
```

### Undo & Recovery
```bash
git restore <file>                  # Discard unstaged edits in working tree
git restore --staged <file>         # Unstage file (keep edits in working tree)
git reset --soft HEAD~1             # Undo last commit, keep changes staged
git revert <commit-sha>             # Create a new commit that safely reverses an old one
git reflog                          # View all recent HEAD positions to recover lost work
```

### GitHub CLI (`gh` — Syllabus Lab)
```bash
gh auth login
gh repo create my-new-repo --public --source=. --remote=origin --push
```
