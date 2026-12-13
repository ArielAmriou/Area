import { Alert } from "@heroui/react";

function FormAlert({ message }: { message: string }) {
  return (
    <Alert className="rounded-[10px] border border-danger" role="alert" status="danger">
      <Alert.Indicator />
      <Alert.Content>
        <Alert.Title className="text-sm">{message}</Alert.Title>
      </Alert.Content>
    </Alert>
  );
}

export default FormAlert;
