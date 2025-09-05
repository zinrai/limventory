#!/usr/bin/env python3

"""
limventory - Ansible Dynamic Inventory for Lima VMs
Generates Ansible inventory from Lima VMs with support for .config.env metadata grouping
"""

import argparse
import json
import re
import subprocess
import sys
from typing import Dict, List, Any


def get_lima_vms() -> List[Dict[str, Any]]:
    """Execute limactl list and return parsed JSON data."""
    try:
        result = subprocess.run(
            ["limactl", "list", "--format", "json"],
            capture_output=True,
            text=True,
            check=True,
        )

        if not result.stdout.strip():
            return []

        # limactl outputs one JSON object per line
        vms = []
        lines = result.stdout.strip().split("\n")
        for line in lines:
            if not line:
                continue
            vm_data = json.loads(line)
            vms.append(vm_data)

        return vms

    except FileNotFoundError:
        print("Error: Lima is not installed or limactl is not in PATH", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"Error executing limactl: {e.stderr}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error parsing limactl output: {e}", file=sys.stderr)
        ys.exit(1)


def sanitize_group_name(name: str) -> str:
    """Sanitize string to be a valid Ansible group name."""
    # Convert to lowercase
    name_lower = name.lower()

    # Replace non-alphanumeric characters with underscore
    sanitized = re.sub(r"[^a-z0-9_]+", "_", name_lower)

    # Collapse multiple underscores into one
    sanitized = re.sub(r"_+", "_", sanitized)

    # Remove leading and trailing underscores
    sanitized = sanitized.strip("_")

    return sanitized


def extract_env_vars(vm: Dict[str, Any]) -> Dict[str, str]:
    """Extract environment variables from VM configuration."""
    config = vm.get("config", {})
    return config.get("env", {})


def create_group_name(key: str, value: str) -> str:
    """Create a group name from an environment variable key-value pair."""
    clean_key = sanitize_group_name(key)
    clean_value = sanitize_group_name(str(value))
    return f"lima_env_{clean_key}_{clean_value}"


def create_host_variables(vm: Dict[str, Any]) -> Dict[str, Any]:
    """Create Ansible host variables for a VM."""
    hostvars = {}

    # Basic connection information
    hostvars["ansible_host"] = vm.get("sshAddress")
    hostvars["ansible_port"] = vm.get("sshLocalPort")

    # User information
    config = vm.get("config", {})
    user_info = config.get("user", {})
    hostvars["ansible_user"] = user_info.get("name")

    # SSH key information
    identity_file = vm.get("IdentityFile")
    if identity_file:
        hostvars["ansible_ssh_private_key_file"] = identity_file

    # Add prefixed environment variables
    for key, value in extract_env_vars(vm).items():
        hostvars[f"lima_env_{key}"] = value

    return hostvars


def filter_running_vms(vms: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Filter VMs to only include running ones with names."""
    running_vms = []
    for vm in vms:
        if vm.get("status") != "Running":
            continue
        if not vm.get("name"):
            continue
        running_vms.append(vm)
    return running_vms


def collect_vm_groups(vm: Dict[str, Any]) -> List[str]:
    """Collect all group names for a VM based on its environment variables."""
    groups = []
    env_vars = extract_env_vars(vm)

    for key, value in env_vars.items():
        group_name = create_group_name(key, value)
        groups.append(group_name)

    return groups


def build_inventory(vms: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Build Ansible inventory structure from Lima VMs."""
    # Initialize base structure
    inventory = {
        "_meta": {"hostvars": {}},
        "all": {"children": ["lima_vms"]},
        "lima_vms": {"hosts": []},
    }

    # Collect dynamic groups
    dynamic_groups = {}

    # Process only running VMs
    running_vms = filter_running_vms(vms)

    for vm in running_vms:
        vm_name = vm["name"]

        # Add host to inventory
        inventory["_meta"]["hostvars"][vm_name] = create_host_variables(vm)
        inventory["lima_vms"]["hosts"].append(vm_name)

        # Assign VM to dynamic groups
        for group_name in collect_vm_groups(vm):
            if group_name not in dynamic_groups:
                dynamic_groups[group_name] = []
            dynamic_groups[group_name].append(vm_name)

    # Merge dynamic groups into inventory
    for group_name, hosts in dynamic_groups.items():
        inventory[group_name] = {"hosts": hosts}

    return inventory


def get_host_vars(vms: List[Dict[str, Any]], hostname: str) -> Dict[str, Any]:
    """Get variables for a specific host."""
    for vm in vms:
        if vm.get("name") == hostname and vm.get("status") == "Running":
            return create_host_variables(vm)

    # Return empty dict if host not found
    return {}


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Ansible Dynamic Inventory for Lima VMs"
    )

    parser.add_argument(
        "--list", action="store_true", help="List all hosts in Ansible inventory format"
    )

    parser.add_argument(
        "--host", metavar="HOSTNAME", help="Get variables for a specific host"
    )

    args = parser.parse_args()

    # Validate arguments
    if not args.list and not args.host:
        parser.error("Either --list or --host must be specified")

    # Get Lima VMs
    vms = get_lima_vms()

    # Handle --list
    if args.list:
        inventory = build_inventory(vms)
        output = json.dumps(inventory, indent=2)
        print(output)
        return

    # Handle --host
    if args.host:
        host_vars = get_host_vars(vms, args.host)
        output = json.dumps(host_vars, indent=2)
        print(output)
        return


if __name__ == "__main__":
    main()
