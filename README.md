# limventory

Ansible Dynamic Inventory for Lima VMs with metadata-driven grouping support.

## Overview

limventory is a ynamic inventory script for Ansible that automatically discovers Lima VMs and organizes them into groups based on their metadata. It leverages Lima's `.config.env` feature to enable declarative, metadata-driven infrastructure management.

## Features

- **Automatic VM Discovery**: Automatically detects all running Lima VMs
- **Metadata-Driven Groups**: Creates dynamic groups based on VM environment variables
- **Zero Configuration**: Works out of the box with standard Lima installations
- **Ansible Native**: Fully compatible with Ansible's dynamic inventory interface

## Requirements

[Lima](https://github.com/lima-vm/lima) installed and accessible via `limactl`

## Usage

Note: This repository includes `ansible.cfg` with `host_key_checking = False` for Lima VM environments.

### Basic Usage with Ansible

Run ansible commands:

```bash
$ ansible -i ./limventory.py all -m ping
```

Target specific groups:

```bash
$ ansible -i ./limventory.py lima_env_role_webserver -m shell -a "nginx -v"
```

Run playbooks:

```bash
$ ansible-playbook -i ./limventory.py site.yml
```

### List All Inventory

```bash
./limventory.py --list
```

Output example:

```json
{
  "_meta": {
    "hostvars": {
      "debian12": {
        "ansible_host": "127.0.0.1",
        "ansible_port": 37073,
        "ansible_user": "user",
        "ansible_ssh_private_key_file": "/home/user/.lima/_config/user",
        "lima_env_ROLE": "webserver",
        "lima_env_BRANCH": "feature-x"
      }
    }
  },
  "all": {
    "children": ["lima_vms"]
  },
  "lima_vms": {
    "hosts": ["debian12", "debian"]
  },
  "lima_env_role_webserver": {
    "hosts": ["debian12"]
  },
  "lima_env_branch_feature_x": {
    "hosts": ["debian12"]
  }
}
```

### Get Host Variables

Get variables for a specific host:

```bash
./limventory.py --host debian12
```

Output example:

```json
{
  "ansible_host": "127.0.0.1",
  "ansible_port": 37073,
  "ansible_user": "user",
  "ansible_ssh_private_key_file": "/home/user/.lima/_config/user",
  "lima_env_ROLE": "webserver",
  "lima_env_BRANCH": "feature-x"
}
```

## Working with Lima VM Metadata

### Setting VM Metadata

When starting Lima VMs, you can inject custom metadata using the `--set` flag:

```bash
# Start a web server VM
limactl start --name web-vm-1 \
  --set='.env.ROLE="webserver"' \
  --set='.env.BRANCH="feature-x"' \
  template://debian

# Start a database VM
limactl start --name db-vm-1 \
  --set='.env.ROLE="database"' \
  --set='.env.TIER="backend"' \
  template://debian
```

### Group Naming Convention

Environment variables are converted to Ansible groups with the following pattern:

- Format: `lima_env_<key>_<value>`
- All names are converted to lowercase
- Non-alphanumeric characters are replaced with underscores

Examples:

- `ROLE=webserver` -> `lima_env_role_webserver`
- `BRANCH=feature-x` ->`lima_env_branch_feature_x`
- `TIER=front-end` -> `lima_env_tier_front_end`

## How It Works

1. **VM Discovery**: Executes `limactl list --format json` to get all VMs
2. **Status Filtering**: Only includes VMs with status "Running"
3. **Group Generation**: Creates groups from `.config.env` metadata
4. **Inventory Output**: Generates Ansible-compatible JSON inventory

## License

This project is licensed under the MIT License - see the [LICENSE](https://opensource.org/license/mit) for details.
