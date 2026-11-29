"""Open an editing session and release it if the requested store is unavailable."""
def open_session(factory, prepare):
    session = factory()
    try:
        prepare(session)
    except BaseException:
        session.close()
        raise
    return session
