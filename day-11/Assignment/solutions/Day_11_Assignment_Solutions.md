# Day 11 Assignment Solutions — End-to-End Git & GitHub Mastery for AI/ML

All 5 levels from `Day_11_Assignment.pdf` with exact commands and expected behavior.

---

## Level 1 — Repository Initialization, Configuration & Three-Tree Inspection
```bash
git config --global user.name "abs6187"
git config --global user.email "23f2000876@ds.study.iitm.ac.in"
git config --list --show-origin

mkdir ml-git-assignment && cd ml-git-assignment
git init
git branch -M main

# Copy train_model.py, .gitignore, README.md here
git status
git add train_model.py .gitignore README.md
git commit -m "Initial commit: baseline ML training script"

# Inspect Git internals
git log --oneline --stat
git cat-file -p HEAD
git cat-file -p HEAD^{tree}

# Compare Three Trees (Working Dir -> Staging Area -> HEAD)
# Edit LEARNING_RATE = 0.005 in train_model.py
git diff                    # Shows Working Dir vs Staging Area
git add train_model.py
git diff                    # Empty (Working Dir == Staging Area)
git diff --staged           # Shows Staging Area vs HEAD
git commit -m "Tune learning rate to 0.005"
```

---

## Level 2 — AI/ML `.gitignore` Hygiene, Untracking & Safe Undo
```bash
# 1. Test .gitignore
mkdir -p .venv && touch .venv/pyvenv.cfg training_data.csv weights.pt .env
git status   # None of these appear as untracked

# 2. Rescue an accidentally tracked file without deleting from disk
echo '{"acc": 0.91}' > temp_export.json
git add temp_export.json && git commit -m "Oops: committed export"
echo "*.json" >> .gitignore
git rm --cached temp_export.json
git add .gitignore
git commit -m "Untrack temp_export.json and ignore JSON exports"
ls -la temp_export.json   # Still exists on disk!

# 3. Unstage & discard edits
# Add a temporary print() to train_model.py
git add train_model.py
git restore --staged train_model.py   # Unstages while keeping local edit
git restore train_model.py            # Discards working directory edit

# 4. Rewrite vs Revert
echo "# experimental note" >> README.md
git add README.md && git commit -m "WIP note"
git reset --soft HEAD~1               # Moves commit back to Staging Area
git status
git commit -m "Document experimental baseline metrics"
git revert HEAD --no-edit             # Safely reverses commit with a new inverse commit
```

---

## Level 3 — Branching, Stashing, Merging, Rebasing & Conflict Resolution
```bash
# 1. Stash unfinished work
echo "Usage: python3 train_model.py" >> README.md
git stash push -m "WIP docs"
git status                            # Clean
git stash pop
git add README.md && git commit -m "Add usage docs"

# 2. Fast-Forward vs 3-Way Merge
git switch -c feature/docs
echo "Run in Python 3.10+" >> README.md
git commit -am "Add Python version note"
git switch main
git merge feature/docs                # Fast-Forward
git branch -d feature/docs

git switch -c feature/metrics
sed -i '1i F1_THRESHOLD = 0.85' train_model.py
git commit -am "Add F1_THRESHOLD"
git switch main
echo "Metrics tracked in MLflow" >> README.md
git commit -am "Update README metrics note"
git merge feature/metrics --no-edit   # 3-Way Merge Commit
git log --oneline --graph --all

# 3. Simulate & Resolve a Merge Conflict
git switch -c feature/epochs-50
# Change EPOCHS = 10 -> EPOCHS = 50
git commit -am "Set EPOCHS = 50"
git switch main
# Change EPOCHS = 10 -> EPOCHS = 25 on the same line
git commit -am "Set EPOCHS = 25"
git merge feature/epochs-50           # Conflict!
# Keep EPOCHS = 50, remove <<<<<<<, =======, >>>>>>> markers
python3 -m py_compile train_model.py
git add train_model.py && git commit --no-edit

# 4. Linear History with Rebase
git switch -c feature/seed
# Add RANDOM_SEED = 42
git commit -am "Add RANDOM_SEED = 42"
git switch main
echo "Seeded experiments" >> README.md
git commit -am "Note reproducible seed"
git switch feature/seed
git rebase main
git switch main
git merge feature/seed                # Fast-Forward
git branch -d feature/seed
```

---

## Level 4 — GitHub CLI, Remotes & Pull Request Workflow
```bash
gh auth login
gh repo create pgcp-ai-git-assignment --public --source=. --remote=origin --push
git remote -v

git switch -c feature/cross-validation
# Add N_FOLDS = 5 to train_model.py
git commit -am "Add 5-fold cross-validation config"
git push -u origin feature/cross-validation

gh pr create --fill
gh pr merge --merge
git switch main
git fetch origin
git pull origin main
```

---

## Level 5 — Disaster Recovery with `git reflog` & Release Tagging
```bash
# Add "# production-ready" to train_model.py and commit
git commit -am "Mark training script production-ready"

# Simulate accidental hard reset
git reset --hard HEAD~1
git log --oneline -n 3

# Recover wiped commit via reflog
git reflog -n 5
# Pick the SHA of "Mark training script production-ready"
git switch -c recovered-release <wiped-commit-hash>
git switch main
git merge recovered-release

# Annotated Release Tag
git tag -a v1.0.0 -m "Release v1.0.0: validated ML training baseline"
git push origin main --tags

# Deliverables check
git log --oneline --graph --all -n 15
git reflog -n 5
```
