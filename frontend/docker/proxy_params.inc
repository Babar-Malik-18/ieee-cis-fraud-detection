proxy_pass $php_backend;
proxy_http_version 1.1;
proxy_set_header Host $host;
# Overwrite (never append) client-supplied values: the PHP API trusts these only
# from this container's fixed address (TRUSTED_PROXIES).
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $remote_addr;
proxy_set_header X-Forwarded-Proto $scheme;
proxy_connect_timeout 5s;
proxy_read_timeout 60s;
client_max_body_size 64k;
