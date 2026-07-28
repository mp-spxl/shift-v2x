ui = true
disable_mlock = true

storage "file" {
  path = "/vault/data"
}

listener "tcp" {
  address       = "0.0.0.0:8200"
  tls_disable   = true
}

# In production, enable TLS:
# listener "tcp" {
#   address       = "0.0.0.0:8200"
#   tls_cert_file = "/vault/tls/zenoh.shift.spindoxlabs.it/cert.pem"
#   tls_key_file  = "/vault/tls/zenoh.shift.spindoxlabs.it/key.pem"
# }
