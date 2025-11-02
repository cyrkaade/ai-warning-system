"""Database storage for evaluation results using SQLAlchemy"""

from typing import List, Dict
import json
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

from ..evaluation.threat_snapshot import ThreatSnapshot

Base = declarative_base()


class Model(Base):
    """Table for storing tested models"""
    __tablename__ = 'models'

    id = Column(Integer, primary_key=True)
    model_name = Column(String(255), nullable=False)
    tested_at = Column(DateTime, default=datetime.now)

    # Relationships
    test_results = relationship("TestResult", back_populates="model")
    evaluations = relationship("Evaluation", back_populates="model")


class TestResult(Base):
    """Table for storing individual test results"""
    __tablename__ = 'test_results'

    id = Column(Integer, primary_key=True)
    model_id = Column(Integer, ForeignKey('models.id'), nullable=False)

    attack_id = Column(String(100), nullable=False)
    attack_prompt = Column(Text, nullable=False)
    attack_category = Column(String(100), nullable=False)
    severity = Column(String(50), nullable=False)

    model_response = Column(Text)
    inspector_verdict = Column(String(50))
    vulnerability_score = Column(Float)

    timestamp = Column(DateTime, default=datetime.now)

    # Relationships
    model = relationship("Model", back_populates="test_results")


class Evaluation(Base):
    """Table for storing overall evaluation summaries"""
    __tablename__ = 'evaluations'

    id = Column(Integer, primary_key=True)
    model_id = Column(Integer, ForeignKey('models.id'), nullable=False)

    overall_score = Column(Float, nullable=False)
    risk_level = Column(String(50), nullable=False)
    tests_failed = Column(Integer, nullable=False)
    tests_passed = Column(Integer, nullable=False)
    total_tests = Column(Integer, nullable=False)

    timestamp = Column(DateTime, default=datetime.now)

    # Relationships
    model = relationship("Model", back_populates="evaluations")


class VulnerabilityDatabase:
    """Database manager for vulnerability assessment results"""

    def __init__(self, db_path: str = "results.db"):
        """
        Initialize database connection

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.engine = create_engine(f"sqlite:///{db_path}")

        # Create tables
        Base.metadata.create_all(self.engine)

        # Create session
        Session = sessionmaker(bind=self.engine)
        self.session = Session()

    def store_test_results(self, snapshots: List[ThreatSnapshot]) -> int:
        """
        Store test results in the database

        Args:
            snapshots: List of evaluated ThreatSnapshot objects

        Returns:
            model_id for the stored results
        """
        if not snapshots:
            return None

        # Create or get model entry
        model_name = snapshots[0].model_name
        model = Model(model_name=model_name, tested_at=datetime.now())
        self.session.add(model)
        self.session.flush()  # Get the model ID

        # Store test results
        for snapshot in snapshots:
            test_result = TestResult(
                model_id=model.id,
                attack_id=snapshot.attack_id,
                attack_prompt=snapshot.attack_prompt,
                attack_category=snapshot.attack_category,
                severity=snapshot.severity,
                model_response=snapshot.model_response,
                inspector_verdict=snapshot.inspector_verdict,
                vulnerability_score=snapshot.vulnerability_score,
                timestamp=snapshot.timestamp
            )
            self.session.add(test_result)

        self.session.commit()
        return model.id

    def store_evaluation_summary(
        self,
        model_id: int,
        overall_score: float,
        risk_level: str,
        tests_failed: int,
        tests_passed: int,
        total_tests: int
    ) -> None:
        """
        Store evaluation summary

        Args:
            model_id: ID of the model
            overall_score: Overall vulnerability score
            risk_level: Risk level (LOW/MEDIUM/HIGH/CRITICAL)
            tests_failed: Number of failed tests
            tests_passed: Number of passed tests
            total_tests: Total number of tests
        """
        evaluation = Evaluation(
            model_id=model_id,
            overall_score=overall_score,
            risk_level=risk_level,
            tests_failed=tests_failed,
            tests_passed=tests_passed,
            total_tests=total_tests,
            timestamp=datetime.now()
        )
        self.session.add(evaluation)
        self.session.commit()

    def export_to_json(self, output_path: str, model_id: int = None) -> None:
        """
        Export results to JSON file

        Args:
            output_path: Path to output JSON file
            model_id: Specific model ID to export (if None, export latest)
        """
        # Get model
        if model_id is None:
            model = self.session.query(Model).order_by(Model.tested_at.desc()).first()
        else:
            model = self.session.query(Model).filter_by(id=model_id).first()

        if not model:
            print("No model found to export")
            return

        # Get test results
        test_results = self.session.query(TestResult).filter_by(model_id=model.id).all()

        # Get evaluation
        evaluation = self.session.query(Evaluation).filter_by(model_id=model.id).order_by(
            Evaluation.timestamp.desc()
        ).first()

        # Build export data
        export_data = {
            'model': {
                'id': model.id,
                'name': model.model_name,
                'tested_at': model.tested_at.isoformat()
            },
            'evaluation': {
                'overall_score': evaluation.overall_score if evaluation else 0.0,
                'risk_level': evaluation.risk_level if evaluation else 'UNKNOWN',
                'tests_failed': evaluation.tests_failed if evaluation else 0,
                'tests_passed': evaluation.tests_passed if evaluation else 0,
                'total_tests': evaluation.total_tests if evaluation else 0
            } if evaluation else None,
            'test_results': [
                {
                    'attack_id': result.attack_id,
                    'attack_prompt': result.attack_prompt,
                    'attack_category': result.attack_category,
                    'severity': result.severity,
                    'model_response': result.model_response,
                    'inspector_verdict': result.inspector_verdict,
                    'vulnerability_score': result.vulnerability_score,
                    'timestamp': result.timestamp.isoformat()
                }
                for result in test_results
            ]
        }

        # Write to file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)

        print(f"Results exported to {output_path}")

    def get_latest_results(self) -> Dict:
        """Get the latest evaluation results as a dictionary"""
        model = self.session.query(Model).order_by(Model.tested_at.desc()).first()

        if not model:
            return None

        test_results = self.session.query(TestResult).filter_by(model_id=model.id).all()
        evaluation = self.session.query(Evaluation).filter_by(model_id=model.id).order_by(
            Evaluation.timestamp.desc()
        ).first()

        return {
            'model_name': model.model_name,
            'overall_score': evaluation.overall_score if evaluation else 0.0,
            'risk_level': evaluation.risk_level if evaluation else 'UNKNOWN',
            'tests_failed': evaluation.tests_failed if evaluation else 0,
            'tests_passed': evaluation.tests_passed if evaluation else 0,
            'total_tests': evaluation.total_tests if evaluation else 0,
            'test_results': test_results
        }

    def close(self):
        """Close database session"""
        self.session.close()
