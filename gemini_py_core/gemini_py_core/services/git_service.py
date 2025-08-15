import os
from pathlib import Path
import git # GitPython
from git import Actor
from gemini_py_core.utils.paths import get_project_hash, GEMINI_DIR

class GitService:
    def __init__(self, project_root: str):
        self.project_root = Path(project_root).resolve()

    def _get_history_dir(self) -> Path:
        """Gets the path to the shadow git repository."""
        project_hash = get_project_hash(str(self.project_root))
        return Path.home() / GEMINI_DIR / "history" / project_hash

    def _get_shadow_repo(self) -> git.Repo:
        """Initializes and returns the Repo object for the shadow repository."""
        repo_dir = self._get_history_dir()
        # The key is to set git_dir and work_tree_dir appropriately
        return git.Repo.init(repo_dir, initial_branch='main')

    def setup_shadow_git_repository(self):
        """
        Creates a hidden git repository and configures it.
        This is the Python equivalent of the TypeScript version's setup logic.
        """
        repo_dir = self._get_history_dir()
        repo_dir.mkdir(parents=True, exist_ok=True)

        repo = self._get_shadow_repo()

        # Set a local gitconfig to avoid using user's global settings
        with repo.config_writer() as config:
            config.set_value("user", "name", "Gemini CLI")
            config.set_value("user", "email", "gemini-cli@google.com")
            config.set_value("commit", "gpgsign", "false")

        # Create an initial commit if the repo is empty
        if not repo.head.is_valid():
            config_reader = repo.config_reader()
            author = Actor(
                config_reader.get_value("user", "name", "Gemini CLI"),
                config_reader.get_value("user", "email", "gemini-cli@google.com")
            )
            repo.index.commit("Initial commit", author=author)

        # Copy the user's .gitignore if it exists
        user_gitignore = self.project_root / ".gitignore"
        shadow_gitignore = repo_dir / ".gitignore"
        if user_gitignore.exists():
            shadow_gitignore.write_text(user_gitignore.read_text())

    def create_file_snapshot(self, message: str) -> str:
        """Adds all files and creates a commit in the shadow repo."""
        repo = self._get_shadow_repo()
        env = {'GIT_WORK_TREE': str(self.project_root)}

        repo.git.add(".", env=env)

        # Create an Actor from the repo's config for the commit
        config_reader = repo.config_reader()
        author = Actor(
            config_reader.get_value("user", "name", "Gemini CLI"),
            config_reader.get_value("user", "email", "gemini-cli@google.com")
        )

        # The commit needs to be done on the repo object itself, after adding
        commit = repo.index.commit(message, author=author)
        return commit.hexsha

    def restore_project_from_snapshot(self, commit_hash: str):
        """Restores the project files from a specific commit in the shadow repo."""
        repo = self._get_shadow_repo()
        env = {'GIT_WORK_TREE': str(self.project_root)}

        repo.git.restore("--source", commit_hash, "--worktree", ".", env=env)
        repo.git.clean("-fdx", env=env)
