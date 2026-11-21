import os
import subprocess
import time


def create_local_commit(repo_path: str, file_path: str, fixed_code: str) -> str:
    """
    Creates a new git branch, commits the fixed code, then returns to the original branch.
    
    Args:
        repo_path: Path to the git repository
        file_path: Path to the file (relative to repo_path) to fix
        fixed_code: The corrected code to write
    
    Returns:
        The name of the branch created
    """
    branch_name = f"auto-fix-{int(time.time())}"
    original_cwd = os.getcwd()
    
    try:
        os.chdir(repo_path)
        
        # Determine current branch (master or main)
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
        original_branch = result.stdout.strip() if result.returncode == 0 else "master"
        
        # Create and checkout new branch
        subprocess.run(
            ["git", "checkout", "-b", branch_name],
            capture_output=True,
            text=True,
            check=True,
        )
        
        # Write the fixed code to the file
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(fixed_code)
        
        # Stage the changes
        subprocess.run(
            ["git", "add", "."],
            capture_output=True,
            text=True,
            check=True,
        )
        
        # Commit the changes
        subprocess.run(
            ["git", "commit", "-m", "🤖 Auto-repair: Fixed CI failure"],
            capture_output=True,
            text=True,
            check=True,
        )
        
        # Return to original branch
        subprocess.run(
            ["git", "checkout", original_branch],
            capture_output=True,
            text=True,
            check=True,
        )
        
        return branch_name
        
    except subprocess.CalledProcessError as e:
        print(f"Git command failed: {e}")
        return ""
    except Exception as e:
        print(f"Error during commit process: {e}")
        return ""
    finally:
        os.chdir(original_cwd)
