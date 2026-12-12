"""Roda dentro do sandbox: liga 127.0.0.1:<porta> ao proxy (socket unix) e executa o comando."""
import socket
import subprocess
import sys
import threading


def pump(src, dst):
    try:
        while data := src.recv(65536):
            dst.sendall(data)
    except OSError:
        pass
    finally:
        try:
            dst.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def handle(conn):
    with conn, socket.socket(socket.AF_UNIX) as up:
        up.connect("/opt/eval/proxy.sock")
        t = threading.Thread(target=pump, args=(conn, up), daemon=True)
        t.start()
        pump(up, conn)
        t.join()


def serve(srv):
    while True:
        conn, _ = srv.accept()
        threading.Thread(target=handle, args=(conn,), daemon=True).start()


server = socket.create_server(("127.0.0.1", int(sys.argv[1])), backlog=64)
threading.Thread(target=serve, args=(server,), daemon=True).start()
sys.exit(subprocess.run(sys.argv[2:]).returncode)
