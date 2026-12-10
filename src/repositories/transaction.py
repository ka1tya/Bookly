def save(session):
    session.commit()

def cancel(session):
    session.rollback()
