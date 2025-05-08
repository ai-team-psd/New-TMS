import { Box, Flex, Text } from '@chakra-ui/react';
import { AlertTriangle } from 'lucide-react';
import React from 'react';

interface AlertProps {
  title: string;
  location: string;
  time: string;
  severity: 'high' | 'medium' | 'low';
}

export const Alert = ({ title, location, time, severity }: AlertProps) => {
  const severityColors = {
    high: 'red',
    medium: 'orange',
    low: 'yellow',
  };
  const color = severityColors[severity];

  return (
    <Box
      p={4}
      borderRadius="lg"
      bg={`${color}.700`}
    >
      <Flex gap={3} align="flex-start">
        <Box
          p={2}
          borderRadius="md"
          bg={`${color}.800`}
          color={`${color}.200`}
        >
          <AlertTriangle size={16} />
        </Box>
        <Box flex="1">
          <Text fontWeight="medium" mb={1} color={"gray.200"}>{title}</Text>
          <Text fontSize="sm" color="gray.400">
            {location}
          </Text>
          <Text fontSize="xs" color="gray.100" mt={1}>
            {time}
          </Text>
        </Box>
      </Flex>
    </Box>
  );
};