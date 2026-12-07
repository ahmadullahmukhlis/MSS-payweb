"""Strict, schema-validated tool invocation for PyWeb's opt-in agent."""
from dataclasses import dataclass
import json
from collections.abc import Callable
from pydantic import BaseModel, RootModel, ValidationError


def _no_duplicates(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError('Duplicate JSON key')
        result[key]=value
    return result


def _invalid_constant(value):
    raise ValueError('Non-finite JSON number')


def decode_output(raw):
    if not isinstance(raw,str) or len(raw)>50000:
        raise ValueError('Invalid model output')
    try:
        value=json.loads(raw,object_pairs_hook=_no_duplicates,parse_constant=_invalid_constant)
    except (ValueError,RecursionError):
        raise ValueError('Invalid model output') from None
    if not isinstance(value,dict):
        raise ValueError('Invalid model output')
    return value


@dataclass(frozen=True)
class AgentTool:
    """A trusted read-only handler receiving a validated Pydantic model."""
    schema: type[BaseModel]
    handler: Callable
    description: str

    def __post_init__(self):
        if not isinstance(self.schema,type) or not issubclass(self.schema,BaseModel) or issubclass(self.schema,RootModel):
            raise TypeError('Expected named-field Pydantic schema')
        if self.schema.model_config.get('extra')!='forbid':
            raise ValueError('Tool schemas must forbid extra fields')
        if not callable(self.handler):
            raise TypeError('Expected tool handler')
        if not isinstance(self.description,str) or not 1<=len(self.description)<=1000:
            raise ValueError('Invalid tool description')
        if len(json.dumps(self.definition(),allow_nan=False).encode('utf-8'))>16000:
            raise ValueError('Tool definition too large')

    def definition(self):
        return {'description':self.description,'parameters':self.schema.model_json_schema()}

    def invoke(self,arguments):
        if not isinstance(arguments,dict):
            raise ValueError('Expected tool argument object')
        try:
            data=self.schema.model_validate(arguments,strict=True)
        except ValidationError:
            raise ValueError('Invalid tool arguments') from None
        return self.handler(data)
