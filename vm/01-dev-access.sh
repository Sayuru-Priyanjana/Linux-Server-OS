#!/bin/sh
# Dev VM access setup (run on host). Reproduces snapshot "dev-access".
# 1) key login (asks VM password once):  ssh-copy-id -i ~/.ssh/infra_os_vm.pub infra-vm
# 2) passwordless sudo for sayuru (asks sudo password once):
ssh -t infra-vm 'echo "sayuru ALL=(ALL) NOPASSWD:ALL" | sudo tee /tmp/90-sayuru >/dev/null \
  && sudo visudo -cf /tmp/90-sayuru \
  && sudo install -m 0440 -o root -g root /tmp/90-sayuru /etc/sudoers.d/90-sayuru-nopasswd \
  && sudo rm /tmp/90-sayuru'
