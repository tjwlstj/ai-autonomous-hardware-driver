# API 참조 문서

이 문서는 AI 기반 자율 하드웨어 드라이버 개발 시스템의 주요 API를 설명합니다.

## 📋 목차

1. [Core 모듈 API](#core-모듈-api)
2. [Verification 모듈 API](#verification-모듈-api)
3. [Deployment 모듈 API](#deployment-모듈-api)
4. [Utils 모듈 API](#utils-모듈-api)
5. [예외 처리](#예외-처리)
6. [사용 예제](#사용-예제)

## 🤖 Core 모듈 API

### HardwareSpec

하드웨어 사양을 정의하는 데이터 클래스입니다.

```python
@dataclass
class HardwareSpec:
    name: str
    device_type: str
    vendor_id: Optional[str] = None
    device_id: Optional[str] = None
    base_address: Optional[str] = None
    irq_number: Optional[int] = None
    registers: Optional[Dict[str, str]] = None
    protocols: Optional[List[str]] = None
    timing_constraints: Optional[Dict[str, int]] = None
    power_requirements: Optional[Dict[str, str]] = None
```

**매개변수:**
- `name` (str): 하드웨어 장치 이름
- `device_type` (str): 장치 타입 (GPIO, UART, SPI, I2C, PCI, USB 등)
- `vendor_id` (Optional[str]): 벤더 ID (16진수 문자열)
- `device_id` (Optional[str]): 장치 ID (16진수 문자열)
- `base_address` (Optional[str]): 베이스 주소 (16진수 문자열)
- `irq_number` (Optional[int]): 인터럽트 번호
- `registers` (Optional[Dict[str, str]]): 레지스터 맵 (이름: 오프셋)
- `protocols` (Optional[List[str]]): 지원 프로토콜 목록
- `timing_constraints` (Optional[Dict[str, int]]): 타이밍 제약사항
- `power_requirements` (Optional[Dict[str, str]]): 전력 요구사항

**예제:**
```python
spec = HardwareSpec(
    name="Advanced_UART_Controller",
    device_type="UART",
    vendor_id="0x1234",
    device_id="0x5678",
    base_address="0x40011000",
    irq_number=37,
    registers={
        "CTRL": "0x00",
        "STATUS": "0x04",
        "DATA": "0x08"
    },
    protocols=["RS232", "RS485"],
    timing_constraints={"max_baud_rate": 921600},
    power_requirements={"voltage": "3.3V", "current": "50mA"}
)
```

### DriverRequirement

드라이버 요구사항을 정의하는 데이터 클래스입니다.

```python
@dataclass
class DriverRequirement:
    target_os: str
    architecture: str
    kernel_version: str
    realtime_requirements: bool = False
    safety_critical: bool = False
    power_management: bool = False
    hot_plug_support: bool = False
```

**매개변수:**
- `target_os` (str): 대상 운영체제 (linux, windows, freebsd)
- `architecture` (str): 대상 아키텍처 (x86, arm, arm64, riscv)
- `kernel_version` (str): 커널 버전
- `realtime_requirements` (bool): 실시간 요구사항 여부
- `safety_critical` (bool): 안전 중요 시스템 여부
- `power_management` (bool): 전력 관리 지원 여부
- `hot_plug_support` (bool): 핫플러그 지원 여부

### AIModelInterface

AI 모델 인터페이스 추상 클래스입니다.

```python
class AIModelInterface(ABC):
    @abstractmethod
    def generate_code(self, prompt: str, max_tokens: int = 2000) -> str:
        """
        주어진 프롬프트로부터 코드를 생성합니다.
        
        Args:
            prompt (str): 코드 생성을 위한 프롬프트
            max_tokens (int): 최대 토큰 수
            
        Returns:
            str: 생성된 코드
        """
        pass
```

### OpenAICodeGenerator

OpenAI API를 사용하는 코드 생성기입니다.

```python
class OpenAICodeGenerator(AIModelInterface):
    def __init__(self, api_key: str, model: str = "gpt-4"):
        """
        OpenAI 코드 생성기를 초기화합니다.
        
        Args:
            api_key (str): OpenAI API 키
            model (str): 사용할 모델명 (기본값: "gpt-4")
        """
```

**메서드:**
- `generate_code(prompt: str, max_tokens: int = 2000) -> str`: 코드 생성
- `set_model(model: str)`: 사용할 모델 변경
- `get_available_models() -> List[str]`: 사용 가능한 모델 목록 반환

### DriverGenerator

메인 드라이버 생성 클래스입니다.

```python
class DriverGenerator:
    def __init__(self, ai_model: AIModelInterface):
        """
        드라이버 생성기를 초기화합니다.
        
        Args:
            ai_model (AIModelInterface): AI 모델 인스턴스
        """
```

**메서드:**

#### generate_driver
```python
def generate_driver(self, hardware_spec: HardwareSpec, 
                   requirements: DriverRequirement) -> Dict[str, Any]:
    """
    하드웨어 사양과 요구사항을 바탕으로 드라이버를 생성합니다.
    
    Args:
        hardware_spec (HardwareSpec): 하드웨어 사양
        requirements (DriverRequirement): 드라이버 요구사항
        
    Returns:
        Dict[str, Any]: 생성 결과
            - success (bool): 성공 여부
            - code (str): 생성된 드라이버 코드
            - metadata (Dict): 메타데이터
            - error (str): 오류 메시지 (실패 시)
    """
```

#### iterative_improvement
```python
def iterative_improvement(self, initial_result: Dict[str, Any], 
                         max_iterations: int = 3) -> Dict[str, Any]:
    """
    반복적 개선을 통해 드라이버 품질을 향상시킵니다.
    
    Args:
        initial_result (Dict[str, Any]): 초기 생성 결과
        max_iterations (int): 최대 반복 횟수
        
    Returns:
        Dict[str, Any]: 개선된 결과
    """
```

## 🔍 Verification 모듈 API

### TestResult

테스트 결과를 나타내는 열거형입니다.

```python
class TestResult(Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WARNING = "WARNING"
    SKIP = "SKIP"
```

### TestCase

테스트 케이스를 정의하는 데이터 클래스입니다.

```python
@dataclass
class TestCase:
    name: str
    description: str
    test_type: str
    priority: str
    timeout: int
    expected_result: str
    test_data: Dict[str, Any]
    dependencies: List[str] = None
```

### TestReport

테스트 결과 리포트를 나타내는 데이터 클래스입니다.

```python
@dataclass
class TestReport:
    test_name: str
    result: TestResult
    execution_time: float
    error_message: Optional[str] = None
    metrics: Optional[Dict[str, float]] = None
    timestamp: datetime = None
```

### ComprehensiveVerificationSystem

포괄적 검증 시스템 클래스입니다.

```python
class ComprehensiveVerificationSystem:
    def __init__(self, config_path: str):
        """
        검증 시스템을 초기화합니다.
        
        Args:
            config_path (str): 설정 파일 경로
        """
```

**메서드:**

#### run_comprehensive_verification
```python
def run_comprehensive_verification(self, driver_code: str, 
                                 source_file: str) -> Dict[str, Any]:
    """
    포괄적 검증을 실행합니다.
    
    Args:
        driver_code (str): 드라이버 소스 코드
        source_file (str): 소스 파일 경로
        
    Returns:
        Dict[str, Any]: 검증 결과
            - formal_verification (Dict): 형식 검증 결과
            - unit_tests (List[TestReport]): 단위 테스트 결과
            - integration_tests (List[TestReport]): 통합 테스트 결과
            - security_analysis (Dict): 보안 분석 결과
            - performance_analysis (Dict): 성능 분석 결과
    """
```

#### generate_report
```python
def generate_report(self, verification_results: Dict[str, Any]) -> str:
    """
    검증 결과 리포트를 생성합니다.
    
    Args:
        verification_results (Dict[str, Any]): 검증 결과
        
    Returns:
        str: 텍스트 형태의 리포트
    """
```

## 🚀 Deployment 모듈 API

### DeploymentStage

배포 단계를 나타내는 열거형입니다.

```python
class DeploymentStage(Enum):
    CANARY = "canary"
    SMALL_SCALE = "small_scale"
    MEDIUM_SCALE = "medium_scale"
    FULL_SCALE = "full_scale"
    ROLLBACK = "rollback"
```

### SystemHealth

시스템 건강 상태를 나타내는 열거형입니다.

```python
class SystemHealth(Enum):
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"
```

### DeploymentTarget

배포 대상을 정의하는 데이터 클래스입니다.

```python
@dataclass
class DeploymentTarget:
    id: str
    name: str
    environment: str
    capacity: int
    current_load: int = 0
    health_status: SystemHealth = SystemHealth.UNKNOWN
    last_update: datetime = field(default_factory=datetime.now)
```

### DeploymentConfig

배포 설정을 정의하는 데이터 클래스입니다.

```python
@dataclass
class DeploymentConfig:
    driver_name: str
    version: str
    rollout_strategy: str
    canary_percentage: int
    small_scale_percentage: int
    medium_scale_percentage: int
    auto_rollback_enabled: bool
    health_check_interval: int = 30
    rollback_threshold: float = 0.05
```

### GradualDeploymentManager

점진적 배포 관리자 클래스입니다.

```python
class GradualDeploymentManager:
    def __init__(self, config: DeploymentConfig, 
                 metrics_collector: MetricsCollector,
                 health_monitor: HealthMonitor):
        """
        배포 관리자를 초기화합니다.
        
        Args:
            config (DeploymentConfig): 배포 설정
            metrics_collector (MetricsCollector): 메트릭 수집기
            health_monitor (HealthMonitor): 건강 상태 모니터
        """
```

**메서드:**

#### start_deployment
```python
def start_deployment(self, targets: List[DeploymentTarget]) -> bool:
    """
    점진적 배포를 시작합니다.
    
    Args:
        targets (List[DeploymentTarget]): 배포 대상 목록
        
    Returns:
        bool: 배포 시작 성공 여부
    """
```

#### rollback_deployment
```python
def rollback_deployment(self, reason: str) -> bool:
    """
    배포를 롤백합니다.
    
    Args:
        reason (str): 롤백 사유
        
    Returns:
        bool: 롤백 성공 여부
    """
```

### MetricsCollector

메트릭 수집기 클래스입니다.

```python
class MetricsCollector:
    def __init__(self, collection_interval: int = 30):
        """
        메트릭 수집기를 초기화합니다.
        
        Args:
            collection_interval (int): 수집 간격 (초)
        """
```

**메서드:**

#### add_target
```python
def add_target(self, target: DeploymentTarget):
    """
    모니터링 대상을 추가합니다.
    
    Args:
        target (DeploymentTarget): 배포 대상
    """
```

#### get_metrics
```python
def get_metrics(self, target_id: str, 
                time_range: Tuple[datetime, datetime]) -> Dict[str, List[float]]:
    """
    특정 대상의 메트릭을 조회합니다.
    
    Args:
        target_id (str): 대상 ID
        time_range (Tuple[datetime, datetime]): 시간 범위
        
    Returns:
        Dict[str, List[float]]: 메트릭 데이터
    """
```

## 🛠️ Utils 모듈 API

### 설정 관리

#### load_config
```python
def load_config(config_path: str) -> Dict[str, Any]:
    """
    설정 파일을 로드합니다.
    
    Args:
        config_path (str): 설정 파일 경로
        
    Returns:
        Dict[str, Any]: 설정 데이터
        
    Raises:
        FileNotFoundError: 설정 파일이 존재하지 않는 경우
        yaml.YAMLError: YAML 파싱 오류
    """
```

#### validate_config
```python
def validate_config(config: Dict[str, Any], schema: Dict[str, Any]) -> bool:
    """
    설정 데이터를 검증합니다.
    
    Args:
        config (Dict[str, Any]): 설정 데이터
        schema (Dict[str, Any]): 검증 스키마
        
    Returns:
        bool: 검증 성공 여부
        
    Raises:
        ValidationError: 검증 실패 시
    """
```

## ⚠️ 예외 처리

### 커스텀 예외 클래스

```python
class DriverGenerationError(Exception):
    """드라이버 생성 중 발생하는 오류"""
    pass

class VerificationError(Exception):
    """검증 과정에서 발생하는 오류"""
    pass

class DeploymentError(Exception):
    """배포 과정에서 발생하는 오류"""
    pass

class ConfigurationError(Exception):
    """설정 관련 오류"""
    pass
```

### 오류 처리 예제

```python
try:
    generator = DriverGenerator(ai_model)
    result = generator.generate_driver(hardware_spec, requirements)
    
    if not result["success"]:
        raise DriverGenerationError(result["error"])
        
except DriverGenerationError as e:
    logger.error(f"드라이버 생성 실패: {e}")
    # 오류 처리 로직
except Exception as e:
    logger.error(f"예상치 못한 오류: {e}")
    # 일반적인 오류 처리
```

## 📚 사용 예제

### 기본 사용법

```python
import os
from src.core import DriverGenerator, OpenAICodeGenerator, HardwareSpec, DriverRequirement
from src.verification import ComprehensiveVerificationSystem
from src.deployment import GradualDeploymentManager, DeploymentConfig

# 1. AI 모델 초기화
api_key = os.getenv("OPENAI_API_KEY")
ai_model = OpenAICodeGenerator(api_key)

# 2. 드라이버 생성기 초기화
generator = DriverGenerator(ai_model)

# 3. 하드웨어 사양 정의
hardware_spec = HardwareSpec(
    name="UART_Controller",
    device_type="UART",
    base_address="0x40011000",
    irq_number=37
)

# 4. 요구사항 정의
requirements = DriverRequirement(
    target_os="linux",
    architecture="arm64",
    kernel_version="5.15.0"
)

# 5. 드라이버 생성
result = generator.generate_driver(hardware_spec, requirements)

if result["success"]:
    print("드라이버 생성 성공!")
    
    # 6. 검증 시스템 초기화 및 실행
    verification_system = ComprehensiveVerificationSystem("config/verification_config.yaml")
    verification_results = verification_system.run_comprehensive_verification(
        result["code"], "generated_driver.c"
    )
    
    # 7. 배포 (검증 성공 시)
    if verification_results["overall_result"] == "PASS":
        config = DeploymentConfig(
            driver_name="UART_Controller_Driver",
            version="1.0.0",
            rollout_strategy="canary"
        )
        # 배포 로직...
else:
    print(f"드라이버 생성 실패: {result['error']}")
```

### 고급 사용법

```python
# 반복적 개선을 통한 드라이버 품질 향상
initial_result = generator.generate_driver(hardware_spec, requirements)
improved_result = generator.iterative_improvement(initial_result, max_iterations=5)

# 커스텀 검증 도구 추가
verification_system = ComprehensiveVerificationSystem("config/verification_config.yaml")
verification_system.add_custom_verifier("my_verifier", MyCustomVerifier())

# 배포 전략 커스터마이징
deployment_manager = GradualDeploymentManager(config, metrics_collector, health_monitor)
deployment_manager.add_deployment_strategy("blue_green", BlueGreenDeployment())
```

---

이 API 참조 문서는 시스템의 주요 구성 요소와 사용법을 설명합니다. 더 자세한 정보나 예제가 필요한 경우 소스 코드의 docstring을 참조하거나 프로젝트 이슈 트래커를 활용해 주세요.

