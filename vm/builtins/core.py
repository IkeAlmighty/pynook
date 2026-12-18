from vm.values import NkInt, NkStream, NkString, NkStream

def pydef_to_nkscope(py_def): pass

def inject_builtins(scope):
    for builtin in BuiltIns.get_builtins():
        scope.assign(
            builtin.name, 
            pydef_to_nkscope(builtin)
        )

class BuiltIns:
    
    @classmethod
    def get_builtins(cls):
        builtins = [
            (name[len("nk_"):], fn)
            for name, fn in inspect.getmembers(cls)
            if name.startswith("nk_")
        ]

        return builtins

    @staticmethod
    def nk_open(address, mode="r"):
        return NkStream(
            kind="file", 
            handle=open(address.value, mode.value)
        )

    @staticmethod
    def nk_connect(address):
        host, port = address.value.split(":")
        s = socket.socket()
        s.connect((host, int(port)))

        return NkStream(
            kind="socket",
            handle=s
        )

    @staticmethod
    def nk_listen(address):
        host, port = address.value.split(":")
        s = socket.socket()

        s.bind((host, int(port)))
        s.listen()

        return NkStream(
            kind="listener",
            handle=s
        )

    @staticmethod
    def nk_accept(listener):
        conn, _ = listener.handle.accept()

        return NkStream(
            kind="socket",
            handle=conn
        )

    @staticmethod
    def nk_read(nk_stream):
        if nk_stream.kind == "file":
            return NkString(nk_stream.handle.read())
        
        if nk_stream.kind == "socket":
            return NkString(
                nk_stream.handle.recv(4096).decode()
            )

        raise Exception(f"cannot read from {nk_stream.kind}")
   
    @staticmethod
    def nk_write(nk_stream, value):
        if nk_stream.kind == "file": 
            nk_stream.handle.write(str(value.value))

            return
        
        if nk_stream.kind == "socket":
            nk_stream.handle.send(str(value.value).encode())

            return

        raise Exception(f"cannot write to {nk_stream.kind}")

    @staticmethod
    def nk_close(nk_stream):
        nk_stream.handle.close()

    @staticmethod
    def time_ns():
        return NkInt(time.time_ns())
