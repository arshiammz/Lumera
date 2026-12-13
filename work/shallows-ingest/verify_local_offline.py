"""Linux verification wrapper: reject creation of sockets in process and descendants."""
import ctypes as c, errno, os, sys
lib=c.CDLL('libseccomp.so.2',use_errno=True)
lib.seccomp_init.argtypes=[c.c_uint32];lib.seccomp_init.restype=c.c_void_p
lib.seccomp_syscall_resolve_name.argtypes=[c.c_char_p];lib.seccomp_syscall_resolve_name.restype=c.c_int
lib.seccomp_rule_add.argtypes=[c.c_void_p,c.c_uint32,c.c_int,c.c_uint];lib.seccomp_rule_add.restype=c.c_int
lib.seccomp_load.argtypes=[c.c_void_p];lib.seccomp_load.restype=c.c_int
lib.seccomp_release.argtypes=[c.c_void_p]
ctx=lib.seccomp_init(0x7fff0000)
if not ctx: raise RuntimeError('seccomp_init failed')
for name in (b'socket',b'socketpair',b'connect',b'bind',b'listen',b'accept',b'accept4',b'sendto',b'sendmsg',b'sendmmsg',b'recvfrom',b'recvmsg',b'recvmmsg',b'io_uring_setup'):
 n=lib.seccomp_syscall_resolve_name(name)
 if n<0 or lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,n,0)<0: raise RuntimeError(f'Cannot block {name}')
if lib.seccomp_load(ctx)<0: raise RuntimeError('seccomp_load failed')
lib.seccomp_release(ctx)
import socket
try:
 socket.socket(socket.AF_INET,socket.SOCK_STREAM)
except PermissionError: pass
else: raise RuntimeError('socket creation not blocked')
print('Verified: socket creation denied by seccomp; filter inherited by children.',file=sys.stderr,flush=True)
os.execv(sys.executable,[sys.executable,*sys.argv[1:]])
