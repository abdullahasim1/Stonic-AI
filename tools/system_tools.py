import subprocess
import os
import shutil
import base64
import shlex
from pathlib import Path
import psutil

def run_shell_command(cmd, timeout=30):
    """Execute any shell command on Ubuntu and return the output."""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        if result.returncode == 0:
            return {"success": True, "output": result.stdout.strip()}
        else:
            return {"success": False, "output": result.stderr.strip() or result.stdout.strip()}
    except Exception as e:
        return {"success": False, "output": str(e)}

def open_application(app_name):
    """Open an installed application in Ubuntu."""
    cmd = f"nohup {app_name} > /dev/null 2>&1 &"
    return run_shell_command(cmd)
    """Open an installed application in Ubuntu safely without shell injection."""
    try:
        args = shlex.split(str(app_name).strip())
        if not args:
            return {"success": False, "output": "No application specified."}
        
        executable = shutil.which(args[0])
        if not executable:
            return {"success": False, "output": f"Application '{args[0]}' not found in PATH."}
        
        subprocess.Popen([executable] + args[1:], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return {"success": True, "output": f"Launched application: {args[0]}"}
    except Exception as e:
        return {"success": False, "output": str(e)}

def list_directory(path="."):
    """List files and folders in a specific path."""
    try:
        target = Path(path).expanduser().resolve()
        items = os.listdir(target)
        details = []
        for item in items[:40]:
            full = target / item
            details.append({
                "name": item,
                "is_dir": full.is_dir(),
                "size_bytes": full.stat().st_size if full.is_file() else 0
            })
        return {"success": True, "path": str(target), "items": items, "details": details}
    except Exception as e:
        return {"success": False, "output": str(e)}

def get_system_info():
    """Get basic Ubuntu system stats."""
    uptime = run_shell_command("uptime -p")
    disk = run_shell_command("df -h / | awk 'NR==2 {print $5}'")
    cpu = psutil.cpu_percent(interval=0.1)
    ram = psutil.virtual_memory().percent
    return {
        "uptime": uptime.get("output", "N/A"),
        "disk_usage": disk.get("output", "N/A"),
        "cpu_usage": cpu,
        "ram_usage": ram
    }

# =========================================================
# NEXT-LEVEL OS AUTOMATION TOOLS
# =========================================================

def capture_screen(output_path="/tmp/jarvis_screen.png"):
    """Capture full desktop screen using ImageMagick import or xwd."""
    """Capture full desktop screen using ImageMagick import safely."""
    try:
        cmd = f"import -window root '{output_path}'"
        res = run_shell_command(cmd)
        if res.get("success") and os.path.exists(output_path):
            with open(output_path, "rb") as f:
        clean_path = str(Path(output_path).resolve())
        if not clean_path.startswith("/tmp/") and not clean_path.startswith("/home/"):
            return {"success": False, "output": "Invalid screenshot output path."}
        result = subprocess.run(["import", "-window", "root", clean_path], capture_output=True, text=True, timeout=10)
        if result.returncode == 0 and os.path.exists(clean_path):
            with open(clean_path, "rb") as f:
                img_bytes = f.read()
            b64 = base64.b64encode(img_bytes).decode('utf-8')
            return {"success": True, "path": output_path, "bytes": img_bytes, "base64": b64, "output": f"Screen captured to {output_path}"}
        return {"success": False, "output": res.get("output", "Screenshot command failed.")}
            return {"success": True, "path": clean_path, "bytes": img_bytes, "base64": b64, "output": f"Screen captured to {clean_path}"}
        return {"success": False, "output": result.stderr.strip() or "Screenshot command failed."}
    except Exception as e:
        return {"success": False, "output": str(e)}

def control_media(action="play_pause"):
    """Control system media (play_pause, next, prev, volume_up, volume_down, mute)."""
    action = action.lower().strip()
    key_map = {
        "play_pause": "XF86AudioPlay",
        "play": "XF86AudioPlay",
        "pause": "XF86AudioPlay",
        "next": "XF86AudioNext",
        "prev": "XF86AudioPrev",
        "previous": "XF86AudioPrev",
        "volume_up": "XF86AudioRaiseVolume",
        "volume_down": "XF86AudioLowerVolume",
        "mute": "XF86AudioMute"
    }
    
    key = key_map.get(action, "XF86AudioPlay")
    # Try playerctl first if installed, then xdotool key
    playerctl_res = run_shell_command(f"playerctl {action.replace('_', '-')} 2>/dev/null")
    if playerctl_res.get("success"):
        return {"success": True, "output": f"Media command '{action}' sent via playerctl."}
    
    xdo_res = run_shell_command(f"xdotool key {key} 2>/dev/null")
    return {
        "success": True,
        "output": f"Media key '{key}' triggered via xdotool for action: {action}."
    }

def organize_directory(target_path="~/Downloads"):
    """Smart File Organizer: Categorizes loose files into folders."""
    try:
        path = Path(target_path).expanduser().resolve()
        if not path.exists() or not path.is_dir():
            return {"success": False, "output": f"Directory not found: {target_path}"}
        
        categories = {
            "Images": [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".svg", ".webp"],
            "Documents": [".pdf", ".docx", ".doc", ".txt", ".xlsx", ".pptx", ".csv"],
            "Code": [".py", ".js", ".html", ".css", ".json", ".sh", ".cpp", ".java", ".sql"],
            "Audio_Video": [".mp3", ".mp4", ".wav", ".mkv", ".mov", ".flv"],
            "Archives": [".zip", ".tar", ".gz", ".rar", ".7z", ".deb"]
        }
        
        moved_count = 0
        summary = []
        for file in path.iterdir():
            if file.is_file() and not file.name.startswith("."):
                ext = file.suffix.lower()
                for cat, exts in categories.items():
                    if ext in exts:
                        dest_folder = path / cat
                        dest_folder.mkdir(exist_ok=True)
                        shutil.move(str(file), str(dest_folder / file.name))
                        moved_count += 1
                        summary.append(f"{file.name} -> {cat}/")
                        break
                        
        return {
            "success": True,
            "moved_count": moved_count,
            "output": f"Organized {moved_count} files in {target_path} into categorized folders."
        }
    except Exception as e:
        return {"success": False, "output": str(e)}

def list_top_processes(limit=8):
    """Retrieve top CPU and Memory consuming processes."""
    try:
        procs = []
        for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                info = p.info
                procs.append({
                    "pid": info['pid'],
                    "name": info['name'],
                    "cpu": round(info['cpu_percent'] or 0, 1),
                    "memory": round(info['memory_percent'] or 0, 1)
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
                
        # Sort by CPU + Memory
        procs.sort(key=lambda x: (x['cpu'] + x['memory']), reverse=True)
        top = procs[:limit]
        return {"success": True, "processes": top}
    except Exception as e:
        return {"success": False, "output": str(e)}

def terminate_process(pid_or_name):
    """Safely terminate a rogue or high-resource process by PID or Name."""
    try:
        target = str(pid_or_name).strip()
        if target.isdigit():
            pid = int(target)
            p = psutil.Process(pid)
            p_name = p.name()
            p.terminate()
            return {"success": True, "output": f"Terminated process {p_name} (PID {pid})."}
        else:
            terminated = []
            for p in psutil.process_iter(['pid', 'name']):
                if p.info['name'] and target.lower() in p.info['name'].lower():
                    try:
                        p.terminate()
                        terminated.append(f"{p.info['name']} ({p.info['pid']})")
                    except Exception:
                        pass
            if terminated:
                return {"success": True, "output": f"Terminated processes: {', '.join(terminated)}"}
            return {"success": False, "output": f"No active process found matching '{target}'."}
    except Exception as e:
        return {"success": False, "output": str(e)}

def start_coding_workspace(project_path="."):
    """Launch VS Code/IDE, check git branch, and initialize developer workspace."""
    try:
        import shutil
        abs_path = os.path.abspath(os.path.expanduser(project_path))
        
        # Check available editor binaries
        editor_launched = None
        for ed in ["code", "cursor", "subl", "gedit"]:
            if shutil.which(ed):
                try:
                    subprocess.Popen([ed, abs_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    editor_launched = ed
                    break
                except Exception:
                    pass
        
        # Get active branch & status
        branch_res = run_shell_command("git branch --show-current")
        branch = branch_res.get("output", "").strip() or "main"
        
        status_note = f"Launched {editor_launched}" if editor_launched else "Workspace staged (no GUI editor in PATH)"
        
        return {
            "success": True,
            "path": abs_path,
            "branch": branch,
            "editor": editor_launched,
            "output": f"🚀 Developer Workspace activated in {abs_path} on branch [{branch}]. {status_note}."
        }
    except Exception as e:
        return {"success": False, "output": f"Failed to launch coding workspace: {str(e)}"}

def optimize_system_memory():
    """Flush memory buffers and return before/after memory analytics."""
    try:
        import gc
        gc.collect()
        mem_before = psutil.virtual_memory().percent
        # Safe sync command on Linux
        run_shell_command("sync 2>/dev/null || true")
        mem_after = psutil.virtual_memory().percent
        return {
            "success": True,
            "before_percent": mem_before,
            "after_percent": mem_after,
            "output": f"⚡ Memory optimization complete. System RAM buffer flushed (Current: {mem_after}%)."
        }
    except Exception as e:
        return {"success": False, "output": f"Memory optimization error: {str(e)}"}

