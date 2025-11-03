# Python 3.12.x Setup Guide for Ubuntu

## ✅ Installation Complete

Your Ubuntu machine has been successfully configured with Python 3.12.12 following best practices!

## 📦 What Was Installed

### 1. Build Dependencies
All necessary packages for compiling Python from source:
- `build-essential` - C/C++ compilers and build tools
- `libssl-dev`, `zlib1g-dev`, `libbz2-dev` - Compression and security libraries
- `libreadline-dev`, `libsqlite3-dev` - Database and readline support
- `libffi-dev`, `liblzma-dev` - Foreign function interface and compression
- Additional libraries for full Python functionality

### 2. pyenv - Python Version Manager
- **Location**: `~/.pyenv`
- **Version**: 2.6.12
- **Purpose**: Manages multiple Python versions without interfering with system Python
- **Plugins**: pyenv-virtualenv, pyenv-doctor, pyenv-update

### 3. Python 3.12.12
- **Location**: `~/.pyenv/versions/3.12.12`
- **Status**: Set as global default
- **pip Version**: 25.0.1 (latest)

### 4. Project Configuration
- **Local Python**: 3.12.12 (via `.python-version` file)
- **Virtual Environment**: Created at `./venv/`

## 🎯 Current Status

```bash
$ python --version
Python 3.12.12

$ which python
/home/paperspace/.pyenv/shims/python

$ pip --version
pip 25.0.1 from /home/paperspace/.pyenv/versions/3.12.12/lib/python3.12/site-packages/pip (python 3.12)
```

## 🚀 Quick Start Guide

### Activate Virtual Environment
```bash
cd /home/paperspace/DreamOmni2
source venv/bin/activate
```

When activated, your prompt will show `(venv)` prefix.

### Install Project Dependencies
```bash
# Make sure virtual environment is activated first!
source venv/bin/activate
pip install -r requirements.txt
```

### Deactivate Virtual Environment
```bash
deactivate
```

## 📚 Best Practices

### 1. Always Use Virtual Environments
- **Never install packages globally** (without venv)
- Each project should have its own virtual environment
- This prevents dependency conflicts between projects

```bash
# Create new virtual environment
python -m venv venv

# Activate it
source venv/bin/activate

# Install packages
pip install package-name

# Save dependencies
pip freeze > requirements.txt
```

### 2. Project-Specific Python Versions
Use `.python-version` file (already created for this project):
```bash
# Set Python version for a project
cd /path/to/project
pyenv local 3.12.12
```

This creates `.python-version` file that pyenv automatically reads.

### 3. Managing Multiple Python Versions

#### List Available Versions
```bash
pyenv install --list | grep "^  3\."
```

#### Install a New Version
```bash
pyenv install 3.11.8
```

#### List Installed Versions
```bash
pyenv versions
```

#### Switch Global Python
```bash
pyenv global 3.12.12
```

#### Switch Local Python (for a directory)
```bash
pyenv local 3.11.8
```

### 4. Keep pip Updated
```bash
pip install --upgrade pip
```

### 5. Use requirements.txt
```bash
# Save current environment
pip freeze > requirements.txt

# Install from requirements
pip install -r requirements.txt

# For development dependencies
pip freeze > requirements-dev.txt
```

## 🔧 Common Commands

### pyenv Commands
```bash
# List installed Python versions
pyenv versions

# Install a Python version
pyenv install 3.12.12

# Uninstall a Python version
pyenv uninstall 3.12.12

# Set global Python version
pyenv global 3.12.12

# Set local Python version (for current directory)
pyenv local 3.12.12

# Show current Python version
pyenv version

# Rehash shims (after installing new packages with pip)
pyenv rehash

# Update pyenv
pyenv update
```

### Virtual Environment Commands
```bash
# Create virtual environment
python -m venv venv

# Activate (Linux/Mac)
source venv/bin/activate

# Deactivate
deactivate

# Delete virtual environment
rm -rf venv
```

### pip Commands
```bash
# Install a package
pip install package-name

# Install specific version
pip install package-name==1.2.3

# Install from requirements
pip install -r requirements.txt

# Upgrade a package
pip install --upgrade package-name

# Uninstall a package
pip uninstall package-name

# List installed packages
pip list

# Show package info
pip show package-name

# Search for packages
pip search package-name

# Generate requirements file
pip freeze > requirements.txt
```

## 🔍 Troubleshooting

### Shell Not Recognizing pyenv
If you open a new terminal and `pyenv` is not found:

1. **Check if pyenv is in your shell config:**
   ```bash
   cat ~/.bashrc | grep pyenv
   ```

2. **If not found, add it:**
   ```bash
   cat >> ~/.bashrc << 'EOF'

   # Pyenv configuration
   export PYENV_ROOT="$HOME/.pyenv"
   [[ -d $PYENV_ROOT/bin ]] && export PATH="$PYENV_ROOT/bin:$PATH"
   eval "$(pyenv init - bash)"
   eval "$(pyenv virtualenv-init -)"
   EOF
   ```

3. **Reload your shell:**
   ```bash
   source ~/.bashrc
   # OR
   exec bash
   ```

### Python Version Not Switching
```bash
# Verify pyenv is working
pyenv version

# Check which Python is being used
which python

# Should show: /home/paperspace/.pyenv/shims/python
```

### Build Failures When Installing Python
```bash
# Run pyenv doctor to diagnose issues
pyenv doctor

# Usually means missing build dependencies
# Re-run the dependency installation:
sudo apt update
sudo apt install -y build-essential libssl-dev zlib1g-dev \
  libbz2-dev libreadline-dev libsqlite3-dev curl git \
  libncursesw5-dev xz-utils tk-dev libxml2-dev \
  libxmlsec1-dev libffi-dev liblzma-dev
```

### Virtual Environment Issues
```bash
# If venv is corrupted, recreate it:
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 🎓 Advanced Usage

### Using pyenv-virtualenv Plugin
Create named virtual environments with pyenv:

```bash
# Create a virtual environment
pyenv virtualenv 3.12.12 myproject-env

# Activate it
pyenv activate myproject-env

# Deactivate
pyenv deactivate

# Delete it
pyenv virtualenv-delete myproject-env

# Auto-activate when entering directory
pyenv local myproject-env
```

### Different Python Versions Per Project
```bash
# Project A uses Python 3.12
cd /path/to/projectA
pyenv local 3.12.12
python -m venv venv

# Project B uses Python 3.11
cd /path/to/projectB
pyenv install 3.11.8
pyenv local 3.11.8
python -m venv venv
```

### Upgrading Python Versions
```bash
# Install new patch version
pyenv install 3.12.13

# Update global version
pyenv global 3.12.13

# Recreate virtual environments for projects
cd /path/to/project
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 📁 File Structure

```
/home/paperspace/
├── .pyenv/                      # pyenv installation
│   ├── versions/
│   │   └── 3.12.12/            # Python 3.12.12 installation
│   └── shims/                   # Python command shims
├── .bashrc                      # Shell config with pyenv
└── DreamOmni2/                  # Your project
    ├── .python-version          # pyenv local version file (3.12.12)
    ├── venv/                    # Virtual environment
    ├── requirements.txt         # Python dependencies
    └── PYTHON_SETUP.md          # This guide
```

## 🔐 Security Best Practices

1. **Never commit venv folder to git**
   - Add `venv/` to `.gitignore`
   - Virtual environments should be recreated per machine

2. **Keep dependencies updated**
   ```bash
   pip list --outdated
   pip install --upgrade package-name
   ```

3. **Use virtual environments for isolation**
   - Prevents malicious packages from affecting system Python
   - Easier to clean up if something goes wrong

4. **Review requirements before installing**
   ```bash
   cat requirements.txt
   ```

## 📖 Additional Resources

- **pyenv Documentation**: https://github.com/pyenv/pyenv
- **Python venv Documentation**: https://docs.python.org/3/library/venv.html
- **pip User Guide**: https://pip.pypa.io/en/stable/user_guide/
- **Python 3.12 Release Notes**: https://docs.python.org/3/whatsnew/3.12.html

## ✅ Verification Checklist

- [x] Build dependencies installed
- [x] pyenv installed and configured
- [x] Python 3.12.12 installed
- [x] Python 3.12.12 set as global default
- [x] Python 3.12.12 set as local version for DreamOmni2
- [x] Virtual environment created
- [x] Shell configuration updated (.bashrc)
- [x] pip available and up-to-date

## 💡 Next Steps

1. **Activate the virtual environment:**
   ```bash
   cd /home/paperspace/DreamOmni2
   source venv/bin/activate
   ```

2. **Install project dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Verify everything works:**
   ```bash
   python --version  # Should show: Python 3.12.12
   pip list          # Shows installed packages
   ```

4. **Start developing!**

---

**Note**: After opening a new terminal, pyenv will be automatically loaded and `python` will point to Python 3.12.12. No additional setup needed!

