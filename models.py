from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import os
from datetime import datetime, date

# Database setup
base_path = os.path.join(os.getcwd(), "appdata")
if not os.path.exists(base_path):
    os.makedirs(base_path)

db_path = os.path.join(base_path, "indexer.db")
engine = create_engine(f'sqlite:///{db_path}')
Session = sessionmaker(bind=engine)
Base = declarative_base()


class Website(Base):
    __tablename__ = 'websites'

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    url = Column(String(500), nullable=False)
    sitemap_url = Column(String(500), nullable=False)
    service_account_json = Column(Text, nullable=False)  # Will store the path to the JSON file
    indexing_requests = relationship("IndexingRequest", back_populates="website")

    def __repr__(self):
        return f"<Website(name='{self.name}', url='{self.url}')>"


class IndexingRequest(Base):
    __tablename__ = 'indexing_requests'

    id = Column(Integer, primary_key=True)
    website_id = Column(Integer, ForeignKey('websites.id'))
    url = Column(String(500), nullable=False)
    submitted_date = Column(DateTime, default=datetime.now)
    is_indexed = Column(Boolean, default=False)
    google_request_id = Column(String(255), nullable=True)  # Store Google's response ID

    website = relationship("Website", back_populates="indexing_requests")

    def __repr__(self):
        return f"<IndexingRequest(url='{self.url}', submitted_date='{self.submitted_date}')>"


class DailyQuota(Base):
    __tablename__ = 'daily_quota'

    id = Column(Integer, primary_key=True)
    website_id = Column(Integer, ForeignKey('websites.id'))
    date = Column(DateTime, default=date.today)
    requests_made = Column(Integer, default=0)

    website = relationship("Website")

    def __repr__(self):
        return f"<DailyQuota(website='{self.website.name}', date='{self.date}', requests='{self.requests_made}')>"


# Create tables
Base.metadata.create_all(engine)