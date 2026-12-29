import uuid
def gid(n): return "{"+str(uuid.uuid5(uuid.NAMESPACE_URL,"n700s-msfs2024/line/"+n))+"}"
