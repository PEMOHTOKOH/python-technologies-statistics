from dataclasses import asdict, dataclass, fields


@dataclass(slots=True)
class VacancyPreview:
    """A vacancy as it is shown in the list of vacancies."""

    id: int
    url: str
    title: str
    company: str
    salary: str
    cities: str
    date: str
    short_description: str


@dataclass(slots=True)
class Vacancy:
    """A vacancy with the full description, ready to be stored."""

    id: int
    url: str
    title: str
    company: str
    salary: str
    cities: str
    date: str
    experience: str
    description: str

    @classmethod
    def from_preview(
        cls, preview: VacancyPreview, experience: str, description: str
    ) -> "Vacancy":
        return cls(
            id=preview.id,
            url=preview.url,
            title=preview.title,
            company=preview.company,
            salary=preview.salary,
            cities=preview.cities,
            date=preview.date,
            experience=experience,
            description=description,
        )

    @classmethod
    def field_names(cls) -> list[str]:
        return [field.name for field in fields(cls)]

    def to_dict(self) -> dict:
        return asdict(self)
