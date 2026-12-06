"""Evaluación experimental de Laya con ofertas sintéticas."""

from time import perf_counter



CRITERIOS = {
    "frontend": "User interfaces and client-side web development",
    "backend": "Server-side applications, APIs and business logic",
    "data": "Data engineering, analytics and machine learning",
    "devops": "Infrastructure, deployment and reliability",
    "other": "Other roles or roles without a clear category",
}

CASOS = [
    (
        "Implement accessible browser interfaces using TypeScript.",
        "frontend",
    ),
    (
        "Improve responsive layouts and client-side performance.",
        "frontend",
    ),
    (
        "Build interactive components for a web application.",
        "frontend",
    ),
    (
        "Maintain a design system and reusable UI components.",
        "frontend",
    ),
    (
        "Implement authentication and REST services in Java.",
        "backend",
    ),
    (
        "Maintain payment processing and server business logic.",
        "backend",
    ),
    (
        "Develop database transactions and microservices.",
        "backend",
    ),
    (
        "Build asynchronous APIs for an e-commerce platform.",
        "backend",
    ),
    (
        "Create predictive models and validate their performance.",
        "data",
    ),
    (
        "Build ETL pipelines and maintain a data warehouse.",
        "data",
    ),
    (
        "Analyze customer trends and produce statistical reports.",
        "data",
    ),
    (
        "Process large datasets using distributed computing.",
        "data",
    ),
    (
        "Automate software deployment and manage CI/CD pipelines.",
        "devops",
    ),
    (
        "Maintain production availability and incident response.",
        "devops",
    ),
    (
        "Provision cloud resources using Terraform.",
        "devops",
    ),
    (
        "Operate Kubernetes clusters and monitoring systems.",
        "devops",
    ),
    (
        "Recruit candidates and coordinate employee interviews.",
        "other",
    ),
    (
        "Perform manual software testing and document defects.",
        "other",
    ),
    (
        "Conduct penetration tests and investigate security risks.",
        "other",
    ),
    (
        "Design marketing campaigns and manage social media.",
        "other",
    ),
]


def predecir(router, texto, criterios):
    preguntas = {
        "categoria": {
            "type": "choice",
            "instructions": (
                "Which professional category best matches "
                "the primary responsibilities of this job?"
            ),
            "criteria": criterios,
        }
    }

    resultado = router.predict(
        texto, preguntas, model="english"
    )

    return resultado["answers"]["categoria"]["choice"]


def main():
    from laya import Router

    router = Router(device="cpu")
    inverso = dict(reversed(list(CRITERIOS.items())))

    aciertos_normal = 0
    aciertos_inverso = 0
    acuerdos = 0
    acuerdos_correctos = 0

    inicio = perf_counter()

    for i, (texto, esperado) in enumerate(CASOS, 1):
        normal = predecir(router, texto, CRITERIOS)
        reverse = predecir(router, texto, inverso)

        aciertos_normal += normal == esperado
        aciertos_inverso += reverse == esperado

        if normal == reverse:
            acuerdos += 1
            acuerdos_correctos += normal == esperado

        print(
            f"{i:02d} | esperado={esperado:8s} "
            f"| normal={normal:8s} "
            f"| inverso={reverse:8s}"
        )

    total = len(CASOS)

    print("\n===== RESULTADOS =====")
    print(f"Orden normal: {aciertos_normal}/{total}")
    print(f"Orden inverso: {aciertos_inverso}/{total}")
    print(f"Estabilidad: {acuerdos}/{total}")
    print(f"Acuerdos correctos: {acuerdos_correctos}/{acuerdos}")

    print(f"Tiempo total: {perf_counter() - inicio:.2f} s")


if __name__ == "__main__":
    main()
