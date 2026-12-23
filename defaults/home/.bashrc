# Persistent project-specific Bash configuration.
case $- in
    *i*) ;;
    *) return ;;
esac

if [[ -r /etc/docker-agent/bashrc ]]; then
    # The image owns this path; lint the source file separately.
    # shellcheck source=/dev/null
    source /etc/docker-agent/bashrc
fi

# Add project-local customizations below.
