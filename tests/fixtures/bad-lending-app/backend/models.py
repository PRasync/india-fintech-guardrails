from sqlalchemy import Column, String
class Borrower(Base):
    __tablename__ = "borrowers"
    aadhaar_number = Column(String(12))
    pan = Column(String(10))
    loan_id = Column(String(20))
