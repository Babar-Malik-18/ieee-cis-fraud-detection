# Portable Ansible control node (works on Windows/macOS/Linux and CI):
# docker CLI + ansible-core + community.docker. Mount the host Docker socket.
#
#   docker build -t fraud-ansible ansible/
#   docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
#     -v "$PWD/ansible:/ansible" -w /ansible fraud-ansible \
#     ansible-playbook -i inventory.ini install_monitoring.yml
FROM docker:29-cli

RUN apk add --no-cache python3 py3-pip \
    && pip install --no-cache-dir --break-system-packages "ansible-core>=2.17,<2.20"

COPY requirements.yml /tmp/requirements.yml
RUN ansible-galaxy collection install -r /tmp/requirements.yml -p /usr/share/ansible/collections

WORKDIR /ansible
ENTRYPOINT []
CMD ["ansible", "--version"]
