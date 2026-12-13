"""HTTP request contracts shared by route modules."""

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .models import Strict
from heteroes.v3.options import LAB_LIMITS
from heteroes.catalog import DEFAULT_SCHEDULER_POLICY, DEFAULT_V3_DECODER, SYNC_MODES, VLLM_DECODER


class Login(BaseModel):
    username: str = Field(max_length=100)
    password: str = Field(max_length=200)


class BackupPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    interval: int = Field(ge=LAB_LIMITS["backup_interval"][0], le=LAB_LIMITS["backup_interval"][1], strict=True)
    retain: int = Field(ge=1, le=1000, strict=True)


class Continuation(Strict):
    runId: str = Field(min_length=1, max_length=128)
    pointId: str = Field(pattern=r"^[a-f0-9]{32}$")


class Configuration(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    name: str = Field(min_length=3, max_length=160)
    modelName: str
    modelArtifactId: str = "qwen-pinned"
    schedulerPolicy: str = DEFAULT_SCHEDULER_POLICY
    allowJoin: bool = Field(default=False, strict=True)  # idle eligible workers may join while it runs (ADR-009)
    syncMode: str = SYNC_MODES[0]
    workerIds: list[str] = Field(min_length=1, max_length=10)
    task: str = "arith16"
    maxGenerations: int = Field(
        default=3, ge=LAB_LIMITS["generations"][0], le=LAB_LIMITS["generations"][1], strict=True
    )
    candidatesPerGeneration: int = Field(
        default=8, ge=LAB_LIMITS["population"][0], le=LAB_LIMITS["population"][1], strict=True
    )
    alpha: float = Field(default=0.001, gt=0, le=1)
    sigma: float = Field(default=0.001, gt=0, le=1)
    decodeEngine: str = "hf_generate"
    datasetIds: list[str] = Field(default_factory=list)
    coordinatorDeviceId: str | None = None
    backupPolicy: dict | None = None
    recipeVersion: int = Field(default=1, ge=1, le=3, strict=True)
    continueFrom: Continuation | None = None
    noiseEngineVersion: Literal["numpy_pcg64_normal_f32_to_f16_v1", "pcg64_u32_to_f16_normal_quantile_v2"] | None = None
    batchSize: int = Field(default=32, ge=LAB_LIMITS["batch_size"][0], le=LAB_LIMITS["batch_size"][1], strict=True)
    batchSeed: int = Field(default=11, ge=LAB_LIMITS["batch_seed"][0], le=LAB_LIMITS["batch_seed"][1], strict=True)
    sigmaSchedule: str = "constant"
    sigmaMinimum: float = Field(default=0.00025, gt=0, le=1)
    maxNewTokens: int = Field(
        default=512, ge=LAB_LIMITS["max_new_tokens"][0], le=LAB_LIMITS["max_new_tokens"][1], strict=True
    )
    weightSpace: dict = Field(default_factory=lambda: {"kind": "full"})
    antithetic: bool = Field(default=False, strict=True)
    scorer: dict | None = None
    coefficientRule: str = "zscore@1"
    # the update formula of Recipe v3 (heteroes.v3.coefficients): alpha schedule, momentum, prompts per generate() call
    alphaSchedule: str = "constant"
    alphaMinimum: float | None = Field(default=None, gt=0, le=1)
    momentumBeta: float | None = Field(default=None, gt=0, lt=1)
    momentumWindow: int = Field(
        default=4, ge=LAB_LIMITS["momentum_window"][0], le=LAB_LIMITS["momentum_window"][1], strict=True
    )
    evalDtype: Literal["float32", "float16"] | None = None  # strict_b22_v1 requires float16 (ADR-013)
    evalChunk: int | None = Field(default=None, strict=True)
    evalChunks: list[int] | None = Field(default=None, max_length=8)  # ADR-010: chunks a worker may use
    sampler: str = Field(default="sha256-python-random-sample-v1", max_length=80)  # or python@1:<sha256>
    candidateSeedNamespace: str | None = Field(default=None, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
    systemPrompt: str | None = Field(default=None, max_length=4000)
    promptFormat: Literal["chat", "raw"] | None = None
    validationInterval: int = Field(
        default=1, ge=LAB_LIMITS["validation_interval"][0], le=LAB_LIMITS["validation_interval"][1], strict=True
    )
    auditRate: float = Field(default=0.05, ge=0, le=1, strict=True)
    # D11 watchdog: explicit finite hard cap per generation and stage-progress stall time (operational, seconds)
    hardCapSeconds: float | None = Field(default=None, ge=60, le=7 * 86400)
    stallSeconds: float | None = Field(default=None, ge=30, le=7 * 86400)
    # Recipe v3 Python scorer / coefficient rule: [{role, name, function, source}] (the lab adds codeSha256)
    pythonCode: list[dict] = Field(default_factory=list, max_length=3)  # scorer, coefficients, sampler

    @model_validator(mode="before")
    @classmethod
    def default_decoder(cls, data):
        """ADR-015: a Recipe v3 experiment that names no decoder uses the vLLM decoder, which evaluates in FP16; Recipe v1
        and v2 keep hf_generate."""
        if isinstance(data, dict) and data.get("recipeVersion") == 3:
            data = {"decodeEngine": DEFAULT_V3_DECODER, **data}
            if data["decodeEngine"] == VLLM_DECODER and data.get("evalDtype") is None:
                data["evalDtype"] = "float16"
        return data


class Registration(Strict):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_.-]*$")
    password: str = Field(max_length=200)
    displayName: str = Field(min_length=1, max_length=100)


class ProfileEdit(Strict):
    displayName: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = Field(default=None, max_length=200)
    bio: str | None = Field(default=None, max_length=1000)


class AccountEdit(Strict):
    accountStatus: Literal["PENDING", "ACTIVE", "REJECTED", "SUSPENDED"] | None = None
    canCreateWorkspace: bool | None = None
    platformAdmin: bool | None = None


class PasswordEdit(Strict):
    currentPassword: str = Field(max_length=200)
    newPassword: str = Field(max_length=200)


class WorkspaceCreate(Strict):
    name: str = Field(min_length=3, max_length=100)
    description: str = Field(default="", max_length=1000)


class Listing(Strict):
    listed: bool = Field(strict=True)


class DefaultCoordinator(Strict):
    deviceId: str | None = Field(max_length=64)


class JoinDecision(Strict):
    approve: bool = Field(strict=True)


class Invite(Strict):
    username: str = Field(min_length=3, max_length=64)


class MemberEdit(Strict):
    role: Literal["ADMIN", "PARTICIPANT"]


class Resume(Strict):
    workerConfigurationConfirmed: Literal[True]


class MembershipRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workerId: str = Field(min_length=1, max_length=100)
    action: Literal["add", "remove", "retry"]
