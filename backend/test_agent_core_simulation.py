import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import json

from backend.models.base import Base
from backend.models.domain.user import Tenant, User, Role
from backend.models.domain.agent import Agent, AgentState, AgentType
from backend.services.agent.agent_factory import AgentFactory
from backend.services.agent.base_agent import BaseAgent
from backend.services.agent.commander_agent import CommanderAgent
from backend.services.agent.guardian_agent import GuardianAgent
from backend.services.rbac.rbac_service import RBACService

# --- Setup for In-Memory SQLite Database for Isolated Testing ---

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="module")
def setup_db():
    """Fixture to create and drop tables for the entire module."""
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def db_session(setup_db):
    """Fixture to provide a clean database session for each test function."""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    # Seed initial data: Roles and a default Tenant
    system_admin_role = Role(name="system_admin", permissions=["*"])
    tenant_admin_role = Role(name="tenant_admin", permissions=["agent:create", "mission:execute"])
    session.add_all([system_admin_role, tenant_admin_role])
    
    default_tenant = Tenant(name="TestTenant")
    session.add(default_tenant)
    session.commit()
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def rbac_service(db_session):
    return RBACService(db_session)

@pytest.fixture
def agent_factory(db_session):
    return AgentFactory(db_session)

@pytest.fixture
def test_user(db_session):
    tenant = db_session.query(Tenant).first()
    user = User(
        email="agent_test@example.com", 
        username="agent_user", 
        hashed_password="h", 
        full_name="Agent Test User", 
        tenant_id=tenant.id
    )
    role = db_session.query(Role).filter(Role.name == "tenant_admin").first()
    user.roles.append(role)
    db_session.add(user)
    db_session.commit()
    return user

@pytest.fixture
def test_agent_model(db_session, test_user):
    agent = Agent(
        name="Test Agent",
        description="A test agent.",
        agent_type=AgentType.WORKER,
        tenant_id=test_user.tenant_id,
        owner_id=test_user.id,
        configuration=json.dumps({"llm_model": "gpt-4", "tools": ["search"]})
    )
    db_session.add(agent)
    db_session.commit()
    return agent

# --- Simulation 2: Agent System Core Tests ---

@patch('backend.services.agent.base_agent.LLMService')
@patch('backend.services.agent.base_agent.ToolService')
def test_base_agent_initialization_and_state(MockToolService, MockLLMService, db_session, test_agent_model):
    """FR-AGENT-100: Test BaseAgent initialization and state management."""
    
    # 1. Initialization
    agent_instance = BaseAgent(db_session, test_agent_model)
    assert agent_instance.model.state == AgentState.PENDING # Initial state from model
    assert agent_instance.model.agent_type == AgentType.WORKER
    assert agent_instance.llm_service is not None
    assert agent_instance.tool_service is not None
    
    # 2. State Transition
    agent_instance.transition_state(AgentState.RUNNING)
    assert agent_instance.model.state == AgentState.RUNNING
    
    # 3. Invalid State Transition (should raise an error or be handled)
    with pytest.raises(ValueError):
        agent_instance.transition_state("INVALID_STATE")
    
    # 4. Database persistence check
    db_session.refresh(test_agent_model)
    assert test_agent_model.state == AgentState.RUNNING

@patch('backend.services.agent.agent_factory.BaseAgent')
def test_agent_factory_creation(MockBaseAgent, agent_factory, db_session, test_user):
    """FR-AGENT-101: Test AgentFactory for creating and retrieving agents."""
    
    # 1. Create a new agent
    new_agent_model = agent_factory.create_agent(
        name="Factory Agent",
        description="Created by factory.",
        agent_type=AgentType.COMMANDER,
        tenant_id=test_user.tenant_id,
        owner_id=test_user.id,
        config={"llm_model": "gpt-4", "tools": ["search"]}
    )
    
    assert new_agent_model.agent_type == AgentType.COMMANDER
    db_session.refresh(new_agent_model)
    assert new_agent_model.name == "Factory Agent"
    
    # 2. Get agent instance (should return a CommanderAgent instance)
    with patch('backend.services.agent.agent_factory.CommanderAgent') as MockCommanderAgent:
        agent_instance = agent_factory.get_agent_instance(new_agent_model)
        MockCommanderAgent.assert_called_once_with(db_session, new_agent_model)
        assert agent_instance is not None

@patch('backend.services.agent.base_agent.LLMService')
@patch('backend.services.agent.base_agent.ToolService')
def test_commander_agent_reflex_substitution(MockToolService, MockLLMService, db_session, test_agent_model):
    """FR-AGENT-200: Test CommanderAgent's reflex substitution logic."""
    
    # Set agent type to Commander
    test_agent_model.agent_type = AgentType.COMMANDER
    db_session.commit()
    
    commander_instance = CommanderAgent(db_session, test_agent_model)
    
    # Test reflex check
    assert commander_instance.check_for_reflex("I need to search for the latest news on the stock market.") == "REFLEX_SEARCH_NEWS"
    assert commander_instance.check_for_reflex("Just a normal thought.") is None
    
    # Test reflex execution
    assert commander_instance.execute_reflex("REFLEX_SEARCH_NEWS") == "Reflex executed: REFLEX_SEARCH_NEWS"

@patch('backend.services.agent.base_agent.LLMService')
@patch('backend.services.agent.base_agent.ToolService')
def test_guardian_agent_risk_threshold(MockToolService, MockLLMService, db_session, test_agent_model):
    """FR-AGENT-300: Test GuardianAgent's risk threshold enforcement."""
    
    # Set agent type to Guardian
    test_agent_model.agent_type = AgentType.GUARDIAN
    test_agent_model.configuration = json.dumps({"risk_threshold": 0.8})
    db_session.commit()
    
    guardian_instance = GuardianAgent(db_session, test_agent_model)
    
    # Test high risk
    with patch.object(GuardianAgent, 'assess_risk', return_value=0.9):
        policy_enforced = guardian_instance.enforce_risk_policy("Simulated high-risk action.")
        assert policy_enforced is True
        db_session.refresh(test_agent_model)
        assert test_agent_model.state == AgentState.PAUSED
        
    # Test low risk
    test_agent_model.state = AgentState.RUNNING # Reset state
    db_session.commit()
    with patch.object(GuardianAgent, 'assess_risk', return_value=0.3):
        policy_enforced_low = guardian_instance.enforce_risk_policy("Simulated low-risk action.")
        assert policy_enforced_low is False
        db_session.refresh(test_agent_model)
        assert test_agent_model.state == AgentState.RUNNING
