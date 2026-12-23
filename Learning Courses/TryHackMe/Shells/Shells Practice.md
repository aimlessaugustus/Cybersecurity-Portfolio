# Shells Practice

The following marks attempts to spawn shells on a Windows host.

Creating an Encrypted Windows Shell

Generating certs on the attacker.

```bash
openssl req -newkey rsa:2048 -nodes \
-keyout shell.key -x509 -days 365 -out shell.crt
cat shell.key shell.crt > shell.pem
ls -la shell.*
```

![alt text](<Default Options.png>)

![alt text](<Shell Creation.png>)
